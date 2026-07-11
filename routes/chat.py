"""
AI 对话路由
提供与 Node.js 后端完全兼容的 LLM 调用端点
"""
import json
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from services.deepseek import deepseek
from db import get_user_credits, deduct_credits

router = APIRouter(prefix="/v1/chat", tags=["chat"])


# ── 请求模型（兼容旧 Node.js 格式 + OpenAI 标准格式） ──

class ChatRequest(BaseModel):
    messages: list[dict]  # [{"role":"user/system/assistant","content":"..."}]
    model: str | None = None
    temperature: float = 0.7
    max_tokens: int = 2048
    stream: bool = False
    response_format: dict | None = None  # { "type": "text" } or { "type": "json_object" }
    user_id: int | None = None  # 用于额度扣减（由 Node.js 代理层传入）


# ── 非流式对话 ─────────────────────────────────────────────

@router.post("/completions")
async def chat_completions(req: ChatRequest, http_req: Request):
    """
    非流式对话。
    Node.js 调用 /api/ai/ptio/common 和 /api/ai-chat/.../messages 时经过代理到达这里。
    支持额度扣减：user_id 非零时自动从 user_account.credits 扣减 token 消耗。
    """
    # 校验 API 配置
    if not deepseek.api_key:
        raise HTTPException(status_code=503, detail="AI 服务未配置")

    # 校验额度
    if req.user_id:
        credits = get_user_credits(req.user_id)
        if credits <= 0:
            raise HTTPException(status_code=403, detail="额度不足")

    # 调用 DeepSeek
    result = await deepseek.chat(
        messages=req.messages,
        model=req.model,
        temperature=req.temperature,
        max_tokens=req.max_tokens,
        response_format=req.response_format,
    )

    # 扣减额度
    tokens = result["usage"]["total_tokens"]
    if tokens > 0 and req.user_id:
        try:
            deduct_credits(req.user_id, tokens)
        except ValueError as e:
            raise HTTPException(status_code=403, detail=str(e))

    return {
        "success": True,
        "content": result["content"],
        "model": result["model"],
        "usage": result["usage"],
    }


# ── 流式对话 (SSE) ─────────────────────────────────────────

@router.post("/completions/stream")
async def chat_completions_stream(req: ChatRequest):
    """
    SSE 流式对话。
    每个事件格式：data: {"type":"content"|"reasoning"|"done"|"error", ...}\n\n
    兼容 Node.js aiController.streamChat 的 SSE 格式。
    """
    if not deepseek.api_key:
        raise HTTPException(status_code=503, detail="AI 服务未配置")

    if req.user_id:
        credits = get_user_credits(req.user_id)
        if credits <= 0:
            raise HTTPException(status_code=403, detail="额度不足")

    stream = deepseek.chat_stream(
        messages=req.messages,
        model=req.model,
        temperature=req.temperature,
        max_tokens=req.max_tokens,
    )

    total_tokens = 0

    async def sse_generator():
        nonlocal total_tokens
        try:
            try:
                async for event in await stream.__aiter__():
                    total_tokens = event.get("usage", {}).get("total_tokens", total_tokens)
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            except TypeError:
                async for event in stream:
                    total_tokens = event.get("usage", {}).get("total_tokens", total_tokens)
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"
        finally:
            # 流结束后扣减额度
            if total_tokens > 0 and req.user_id:
                try:
                    deduct_credits(req.user_id, total_tokens)
                except ValueError:
                    pass  # 静默失败，不影响流式响应

    return StreamingResponse(
        sse_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ── 健康检查 ────────────────────────────────────────────────

@router.get("/health")
async def health():
    return {
        "status": "ok",
        "provider": "deepseek",
        "configured": bool(deepseek.api_key),
    }
