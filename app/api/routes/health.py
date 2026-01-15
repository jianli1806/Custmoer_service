from fastapi import APIRouter, HTTPException
from typing import Dict, Any
import logging
import time
from app.config.settings import settings
from app.data.database import db_manager
from app.data.vector_store import vector_store
from app.retrieval.cache_manager import cache_manager

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["health"])

@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """
    基础健康检查
    
    Returns:
        系统健康状态
    """
    return {
        "status": "healthy",
        "version": settings.VERSION,
        "timestamp": time.time()
    }

@router.get("/health/detailed")
async def detailed_health_check() -> Dict[str, Any]:
    """
    详细健康检查
    
    Returns:
        各组件详细健康状态
    """
    health_status = {
        "status": "healthy",
        "version": settings.VERSION,
        "timestamp": time.time(),
        "components": {}
    }
    
    # 检查数据库连接
    try:
        async with db_manager.get_session() as session:
            await session.execute("SELECT 1")
        health_status["components"]["database"] = {"status": "healthy"}
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        health_status["components"]["database"] = {
            "status": "unhealthy", 
            "error": str(e)
        }
        health_status["status"] = "degraded"
    
    # 检查缓存
    try:
        cache_stats = await cache_manager.get_cache_stats()
        health_status["components"]["cache"] = {
            "status": "healthy",
            "stats": cache_stats
        }
    except Exception as e:
        logger.error(f"Cache health check failed: {e}")
        health_status["components"]["cache"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        health_status["status"] = "degraded"
    
    # 检查向量数据库
    try:
        vector_stats = await vector_store.get_collection_stats()
        health_status["components"]["vector_store"] = {
            "status": "healthy",
            "stats": vector_stats
        }
    except Exception as e:
        logger.error(f"Vector store health check failed: {e}")
        health_status["components"]["vector_store"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        health_status["status"] = "degraded"
    
    # 检查Ollama连接
    try:
        import ollama
        client = ollama.Client(host=settings.OLLAMA_BASE_URL)
        models = client.list()
        health_status["components"]["ollama"] = {
            "status": "healthy",
            "models_count": len(models.get("models", []))
        }
    except Exception as e:
        logger.error(f"Ollama health check failed: {e}")
        health_status["components"]["ollama"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        health_status["status"] = "degraded"
    
    return health_status

@router.get("/health/ready")
async def readiness_check() -> Dict[str, Any]:
    """
    就绪性检查 - 用于K8s readiness probe
    
    Returns:
        系统就绪状态
    """
    try:
        # 检查关键组件
        async with db_manager.get_session() as session:
            await session.execute("SELECT 1")
        
        # 检查向量数据库是否有数据
        stats = await vector_store.get_collection_stats()
        if stats.get("document_count", 0) == 0:
            raise Exception("Vector store not ready - no documents loaded")
        
        return {
            "status": "ready",
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        raise HTTPException(status_code=503, detail="Service not ready")

@router.get("/health/live")
async def liveness_check() -> Dict[str, Any]:
    """
    存活性检查 - 用于K8s liveness probe
    
    Returns:
        系统存活状态
    """
    return {
        "status": "alive",
        "timestamp": time.time()
    }