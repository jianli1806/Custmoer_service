from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks, Request
from fastapi.responses import JSONResponse
from typing import List, Dict, Any
import logging
import uuid
import time
from app.data.models import ChatRequest, ChatResponse
from app.services.rag_pipeline import rag_pipeline
from app.data.database import chat_log_repo
from app.retrieval.cache_manager import cache_manager

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["chat"])

# 添加OPTIONS处理
@router.options("/chat")
async def chat_options():
    """处理聊天端点的OPTIONS请求"""
    return JSONResponse(
        content={"message": "OK"},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization",
        }
    )

@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(
    request: ChatRequest,
    background_tasks: BackgroundTasks
) -> ChatResponse:
    """
    智能客服聊天接口
    
    Args:
        request: 聊天请求
        background_tasks: 后台任务
        
    Returns:
        ChatResponse: 聊天响应
    """
    start_time = time.time()
    
    try:
        logger.info(f"Received chat request: {request.query[:50]}...")
        
        # 验证请求
        if not request.query.strip():
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        # 生成会话ID
        if not request.session_id:
            request.session_id = str(uuid.uuid4())
        
        # 调用RAG管道生成回复
        response = await rag_pipeline.generate_response(request)
        
        # 后台记录聊天日志
        background_tasks.add_task(
            log_chat_interaction,
            response.session_id,
            request.query,
            response.response,
            response.intent,
            response.retrieval_method,
            response.response_time
        )
        
        logger.info(f"Chat request processed: session={response.session_id}, "
                   f"intent={response.intent}, method={response.retrieval_method}, "
                   f"time={response.response_time:.3f}s")
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat endpoint error: {e}")
        response_time = time.time() - start_time
        
        return ChatResponse(
            response="抱歉，系统暂时无法处理您的请求，请稍后再试。",
            session_id=request.session_id or str(uuid.uuid4()),
            intent="error",
            confidence=0.0,
            retrieval_method="error",
            sources=[],
            response_time=response_time
        )

@router.get("/chat/history/{session_id}")
async def get_chat_history(
    session_id: str,
    limit: int = 20
) -> Dict[str, Any]:
    """
    获取聊天历史
    
    Args:
        session_id: 会话ID
        limit: 返回记录数限制
        
    Returns:
        聊天历史记录
    """
    try:
        # 这里可以扩展从数据库获取历史记录
        # 暂时返回基本响应
        return {
            "session_id": session_id,
            "history": [],
            "count": 0
        }
    except Exception as e:
        logger.error(f"Get chat history error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get chat history")

@router.post("/chat/feedback")
async def submit_feedback(
    feedback_data: Dict[str, Any]
) -> Dict[str, str]:
    """
    提交用户反馈
    
    Args:
        feedback_data: 反馈数据
        
    Returns:
        反馈提交结果
    """
    try:
        session_id = feedback_data.get("session_id")
        satisfaction_score = feedback_data.get("satisfaction_score")
        comments = feedback_data.get("comments", "")
        
        if not session_id or satisfaction_score is None:
            raise HTTPException(status_code=400, detail="Missing required feedback data")
        
        # 这里可以保存反馈到数据库
        logger.info(f"Feedback received: session={session_id}, "
                   f"score={satisfaction_score}, comments={comments}")
        
        return {"status": "success", "message": "Feedback submitted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Submit feedback error: {e}")
        raise HTTPException(status_code=500, detail="Failed to submit feedback")

async def log_chat_interaction(
    session_id: str,
    user_query: str,
    bot_response: str,
    intent: str,
    retrieval_method: str,
    response_time: float
):
    """后台任务：记录聊天交互"""
    try:
        await chat_log_repo.save_chat_log(
            session_id=session_id,
            user_query=user_query,
            bot_response=bot_response,
            intent=intent,
            retrieval_method=retrieval_method,
            response_time=response_time
        )
    except Exception as e:
        logger.error(f"Failed to log chat interaction: {e}")

@router.get("/chat/stats")
async def get_chat_stats() -> Dict[str, Any]:
    """
    获取聊天统计信息
    
    Returns:
        统计信息
    """
    try:
        # 获取缓存统计
        cache_stats = await cache_manager.get_cache_stats()
        
        # 这里可以添加更多统计信息
        stats = {
            "cache_stats": cache_stats,
            "system_status": "healthy",
            "timestamp": time.time()
        }
        
        return stats
        
    except Exception as e:
        logger.error(f"Get chat stats error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get stats")