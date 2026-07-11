"""
DeepSeek API 客户端（OpenAI 兼容格式）
负责所有 LLM 调用：单轮、多轮、流式、打卡总结
"""
import json
import time
from typing import AsyncIterator
import httpx
from config import settings


class DeepSeekClient:
    """
    封装 DeepSeek API 调用，兼容 OpenAI chat/completions 格式。
    支持：
      - 普通对话
      - 流式 SSE 对话
      - 系统提示词
      - JSON 结构化输出
    """

    def __init__(self):
        self.api_key = settings.deepseek_api_key
        self.base_url = settings.deepseek_base_url.rstrip("/")
        self.default_model = settings.default_model

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    # ── 非流式 ──────────────────────────────────────────────

    async def chat(
        self,
        messages: list[dict],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        response_format: dict | None = None,
    ) -> dict:
        """
        非流式对话，返回 { content, model, usage: { prompt_tokens, completion_tokens, total_tokens } }
        """
        body: dict = {
            "model": model or self.default_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        if response_format:
            body["response_format"] = response_format

        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                f"{self.base_url}/v1/chat/completions",
                headers=self._headers(),
                json=body,
            )
            resp.raise_for_status()
            data = resp.json()

        choice = data["choices"][0]["message"]
        usage = data.get("usage", {})

        return {
            "content": choice.get("content", ""),
            "model": data.get("model", model or self.default_model),
            "usage": {
                "prompt_tokens": usage.get("prompt_tokens", 0),
                "completion_tokens": usage.get("completion_tokens", 0),
                "total_tokens": usage.get("total_tokens", 0),
            },
        }

    # ── 流式 (SSE) ──────────────────────────────────────────

    async def chat_stream(
        self,
        messages: list[dict],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> AsyncIterator[dict]:
        """
        流式对话生成器。
        每步 yield:
          { "type": "content",  "content": "片段" }
          { "type": "reasoning", "content": "思考过程" }
          { "type": "done",     "usage": {...} }
          { "type": "error",    "message": "..." }
        """
        body: dict = {
            "model": model or self.default_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
            "stream_options": {"include_usage": True},
        }

        async with httpx.AsyncClient(timeout=180.0) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/v1/chat/completions",
                headers=self._headers(),
                json=body,
            ) as response:
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if not line or not line.startswith("data: "):
                        continue
                    data_str = line[6:].strip()
                    if data_str == "[DONE]":
                        break

                    try:
                        chunk = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue

                    choices = chunk.get("choices", [])
                    if not choices:
                        # 最后一个块可能只有 usage
                        usage = chunk.get("usage")
                        if usage:
                            yield {
                                "type": "done",
                                "usage": {
                                    "prompt_tokens": usage.get("prompt_tokens", 0),
                                    "completion_tokens": usage.get("completion_tokens", 0),
                                    "total_tokens": usage.get("total_tokens", 0),
                                },
                            }
                        continue

                    delta = choices[0].get("delta", {})
                    reasoning = delta.get("reasoning_content")
                    content = delta.get("content")

                    if reasoning:
                        yield {"type": "reasoning", "content": reasoning}
                    if content:
                        yield {"type": "content", "content": content}

                    # usage 可能在非最后一个块也出现
                    usage = chunk.get("usage")
                    if usage:
                        yield {
                            "type": "done",
                            "usage": {
                                "prompt_tokens": usage.get("prompt_tokens", 0),
                                "completion_tokens": usage.get("completion_tokens", 0),
                                "total_tokens": usage.get("total_tokens", 0),
                            },
                        }


# 全局单例
deepseek = DeepSeekClient()
