"""FastAPI 主应用"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import init_db
from app.api import papers_router, tasks_router, ws_router, figures_router, tables_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期"""
    # 启动时
    await init_db()
    yield
    # 关闭时
    pass


app = FastAPI(
    title=settings.APP_NAME,
    description="AI 论文写作助手 API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(papers_router, prefix="/api")
app.include_router(tasks_router, prefix="/api")
app.include_router(figures_router, prefix="/api")
app.include_router(tables_router, prefix="/api")
app.include_router(ws_router, prefix="/api")


@app.get("/")
async def root():
    """根路由"""
    return {
        "name": settings.APP_NAME,
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "ok"}
