import logging
from typing import Dict, Any, Optional
from langsmith import Client
from app.config.settings import settings

logger = logging.getLogger(__name__)

class LangSmithTracer:
    """LangSmith链路追踪"""
    
    def __init__(self):
        self.client = None
        self.enabled = bool(settings.LANGSMITH_API_KEY)
        
        if self.enabled:
            try:
                self.client = Client(
                    api_key=settings.LANGSMITH_API_KEY,
                    api_url="https://api.smith.langchain.com"
                )
                logger.info("LangSmith tracer initialized")
            except Exception as e:
                logger.error(f"Failed to initialize LangSmith: {e}")
                self.enabled = False
    
    def trace_chat_request(
        self,
        session_id: str,
        user_query: str,
        response: str,
        intent: str,
        retrieval_method: str,
        sources: list,
        duration: float,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """追踪聊天请求"""
        if not self.enabled:
            return
        
        try:
            trace_data = {
                "session_id": session_id,
                "user_query": user_query,
                "response": response,
                "intent": intent,
                "retrieval_method": retrieval_method,
                "sources": sources,
                "duration": duration,
                "metadata": metadata or {}
            }
            
            # 创建LangSmith运行记录
            run = self.client.create_run(
                name="chat_request",
                run_type="chain",
                project_name=settings.LANGSMITH_PROJECT,
                inputs={"query": user_query},
                outputs={"response": response},
                extra=trace_data
            )
            
            logger.debug(f"LangSmith trace created: {run.id}")
            
        except Exception as e:
            logger.error(f"Failed to trace chat request: {e}")
    
    def trace_retrieval(
        self,
        query: str,
        method: str,
        results_count: int,
        duration: float,
        success: bool
    ):
        """追踪检索过程"""
        if not self.enabled:
            return
        
        try:
            self.client.create_run(
                name="retrieval",
                run_type="retriever",
                project_name=settings.LANGSMITH_PROJECT,
                inputs={"query": query, "method": method},
                outputs={"results_count": results_count, "success": success},
                extra={"duration": duration}
            )
            
        except Exception as e:
            logger.error(f"Failed to trace retrieval: {e}")

# 全局追踪器
langsmith_tracer = LangSmithTracer()