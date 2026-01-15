import logging
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app, generate_latest
from fastapi.responses import Response

from app.config.settings import settings
from app.api.routes import chat, health
from app.api.middleware.monitoring import MonitoringMiddleware
from app.data.database import db_manager
from app.data.vector_store import vector_store, DocumentLoader
from app.retrieval.cache_manager import cache_manager

# 设置日志
logging.basicConfig(
    level=logging.INFO if not settings.DEBUG else logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    logger.info("Starting up application...")
    
    try:
        # 初始化数据库
        await db_manager.init_db()
        logger.info("Database initialized")
        
        # 初始化缓存
        await cache_manager.initialize()
        logger.info("Cache manager initialized")
        
        # 初始化向量存储
        await vector_store.initialize()
        logger.info("Vector store initialized")
        
        # 检查并加载FAQ文档
        stats = await vector_store.get_collection_stats()
        if stats.get("document_count", 0) == 0:
            logger.info("Loading FAQ documents to vector store...")
            faq_docs = await DocumentLoader.load_faq_documents()
            if faq_docs:
                await vector_store.add_documents(faq_docs)
                logger.info(f"Loaded {len(faq_docs)} FAQ documents")
        
        logger.info("✅ Application startup completed!")
        
    except Exception as e:
        logger.error(f"❌ Application startup failed: {e}")
        raise
    
    yield
    
    # 关闭时清理
    logger.info("Shutting down application...")
    await cache_manager.close()
    await vector_store.close()
    await db_manager.close()
    logger.info("Application shutdown completed")

# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan
)

# 添加CORS中间件 - 在其他中间件之前
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001"
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# 添加监控中间件
app.add_middleware(MonitoringMiddleware)

# 注册路由
app.include_router(chat.router)
app.include_router(health.router)

# Prometheus指标端点
@app.get("/metrics")
async def metrics():
    """Prometheus指标端点"""
    from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/")
async def root():
    """根端点"""
    return {
        "message": "智能客服RAG系统",
        "version": settings.VERSION,
        "docs": "/docs"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )