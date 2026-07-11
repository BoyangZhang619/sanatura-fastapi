"""
Sanatura FastAPI — AI 模型网关
接收 Node.js 后端的 LLM 调用请求，转发至 DeepSeek API
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from routes.chat import router as chat_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动/关闭钩子"""
    if not settings.is_configured:
        print("⚠️  DEEPSEEK_API_KEY 未设置，AI 功能不可用。请在 .env 中配置。")
    else:
        print(f"✅ DeepSeek API 已配置 ({settings.default_model})")
    print(f"🚀 FastAPI 服务启动在端口 {settings.port}")
    yield
    print("🛑 FastAPI 服务关闭")


app = FastAPI(
    title="Sanatura AI Gateway",
    description="LLM 调用网关 — 对接 DeepSeek API，为 Node.js 后端提供 AI 能力",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS（内网调用不需要严格限制，但保留基本配置）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 路由注册
app.include_router(chat_router)


# 健康检查（根路径）
@app.get("/")
async def root():
    return {"service": "sanatura-fastapi", "status": "running"}


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "provider": "deepseek",
        "model": settings.default_model,
        "configured": settings.is_configured,
    }


# ── 启动入口 ────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=settings.port, reload=True)
