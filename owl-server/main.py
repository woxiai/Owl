"""
Owl Fund NAV System — FastAPI 入口
启动: uvicorn main:app --host 0.0.0.0 --port 8000 --reload
"""

import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware

from config.settings import settings
from utils.database import init_db
from api import auth, fund, kline, strategy, backtest, signal, portfolio, system


# --------------- 生命周期管理 ---------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：启动与关闭"""
    # 启动时初始化数据库
    await init_db()

    # 启动采集调度器
    from services.collector.scheduler import collector_scheduler
    collector_scheduler.start()

    yield

    # 关闭时停止调度器
    collector_scheduler.stop()


# --------------- 创建应用 ---------------

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="基金净值采集与分析系统 API",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)


# --------------- CORS 中间件 ---------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------- 请求日志中间件 ---------------

class RequestLogMiddleware(BaseHTTPMiddleware):
    """记录请求耗时与基本信息"""

    async def dispatch(self, request: Request, call_next):
        import time
        start = time.time()
        response: Response = await call_next(request)
        duration_ms = int((time.time() - start) * 1000)

        # 跳过健康检查等高频接口的日志
        if not request.url.path.startswith("/docs") and not request.url.path.startswith("/redoc"):
            try:
                from utils.database import async_session_factory
                from models.system import SystemLog
                async with async_session_factory() as db:
                    log = SystemLog(
                        module="system",
                        action=f"{request.method} {request.url.path}",
                        level="info",
                        message=f"{request.method} {request.url.path} -> {response.status_code}",
                        detail={"duration_ms": duration_ms, "query": str(request.query_params)},
                        ip_address=request.client.host if request.client else None,
                        user_agent=request.headers.get("user-agent", ""),
                        duration_ms=duration_ms,
                    )
                    db.add(log)
                    await db.commit()
            except Exception:
                pass  # 日志写入失败不影响请求

        return response


app.add_middleware(RequestLogMiddleware)


# --------------- 注册路由 ---------------

app.include_router(auth.router)
app.include_router(fund.router)
app.include_router(kline.router)
app.include_router(strategy.router)
app.include_router(backtest.router)
app.include_router(signal.router)
app.include_router(portfolio.router)
app.include_router(system.router)


# --------------- 健康检查 ---------------

@app.get("/health")
async def health_check():
    """健康检查接口"""
    return {"status": "ok", "version": settings.app_version}


@app.get("/")
async def root():
    """根路径重定向到文档"""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
    }


# --------------- WebSocket 接口 ---------------

from fastapi import WebSocket, WebSocketDisconnect


@app.websocket("/ws/signals")
async def ws_signals(websocket: WebSocket):
    """实时信号推送 WebSocket"""
    await websocket.accept()
    try:
        while True:
            # 心跳保活
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        pass


@app.websocket("/ws/nav-update")
async def ws_nav_update(websocket: WebSocket):
    """净值更新通知 WebSocket"""
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        pass
