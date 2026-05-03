from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core.config import settings
from app.core.database import init_databases, close_databases

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化数据库
    await init_databases()
    yield
    # 关闭时清理资源
    await close_databases()

# 创建 FastAPI 应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan
)

# 配置 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 根路由
@app.get("/")
async def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running"
    }

# 健康检查路由
@app.get("/health")
async def health_check():
    return {"status": "healthy"}

# 导入并注册路由
from app.routers import logs, metrics, traces, queries, alerts, dashboards

app.include_router(logs.router, prefix="/api/logs", tags=["日志"])
app.include_router(metrics.router, prefix="/api/metrics", tags=["指标"])
app.include_router(traces.router, prefix="/api/traces", tags=["追踪"])
app.include_router(queries.router, prefix="/api/queries", tags=["查询"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["警报"])
app.include_router(dashboards.router, prefix="/api/dashboards", tags=["仪表盘"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
