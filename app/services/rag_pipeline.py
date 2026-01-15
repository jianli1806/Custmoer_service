import ollama
from typing import List, Dict, Any, Optional
import logging
import time
from app.config.settings import settings
from app.data.models import Document, ChatRequest, ChatResponse
from app.retrieval.hybrid_retriever import hybrid_retriever
# 在原有代码基础上添加监控导入和调用
from app.monitoring.metrics import metrics_collector
from app.monitoring.tracing import langsmith_tracer

logger = logging.getLogger(__name__)

class RAGPipeline:
    """RAG (Retrieval-Augmented Generation) 管道"""
    
    def __init__(self):
        self.ollama_client = ollama.Client(host=settings.OLLAMA_BASE_URL)
        self.chat_model = settings.OLLAMA_MODEL
    
    async def generate_response(self, request: ChatRequest) -> ChatResponse:
        """
        生成RAG响应
        
        Args:
            request: 聊天请求
            
        Returns:
            ChatResponse: 聊天响应
        """
        start_time = time.time()
        
        try:
            # 1. 检索相关文档
            retrieval_result = await hybrid_retriever.retrieve(
                request.query, 
                max_docs=settings.MAX_RETRIEVAL_DOCS
            )
            
            # 2. 构建提示词
            prompt = self._build_prompt(
                query=request.query,
                documents=retrieval_result["documents"],
                context=request.context
            )
            
            # 3. 生成回复
            response_text = await self._generate_llm_response(prompt)
            
            # 4. 后处理
            final_response = self._post_process_response(
                response_text, 
                retrieval_result,
                request.query
            )
            
            response_time = time.time() - start_time
            
            return ChatResponse(
                response=final_response,
                session_id=request.session_id or "default",
                intent=retrieval_result["intent"],
                confidence=retrieval_result["confidence"],
                retrieval_method=retrieval_result["retrieval_method"],
                sources=retrieval_result["sources"],
                response_time=response_time
            )
            
        except Exception as e:
            logger.error(f"RAG pipeline failed: {e}")
            response_time = time.time() - start_time
            
            return ChatResponse(
                response="抱歉，我现在无法处理您的请求，请稍后再试。",
                session_id=request.session_id or "default",
                intent="error",
                confidence=0.0,
                retrieval_method="error",
                sources=[],
                response_time=response_time
            )
    
    def _build_prompt(
        self, 
        query: str, 
        documents: List[Document], 
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """构建提示词"""
        
        # 基础系统提示
        system_prompt = """你是一个专业的智能客服助手，专门为电商平台提供客户服务。

请遵循以下规则：
1. 始终保持礼貌、专业和友好的语气
2. 基于提供的相关信息回答问题
3. 如果信息不足以回答问题，请诚实说明并提供可能的帮助
4. 回答要简洁明了，重点突出
5. 对于订单、物流、退款等具体问题，提供准确的信息
6. 如果涉及敏感问题或无法处理的请求，引导用户联系人工客服"""
        
        # 构建上下文信息
        context_info = ""
        if documents:
            context_info = "\n相关信息：\n"
            for i, doc in enumerate(documents, 1):
                context_info += f"{i}. {doc.content}\n"
        
        # 添加会话上下文
        session_context = ""
        if context and "previous_messages" in context:
            session_context = "\n对话历史：\n"
            for msg in context["previous_messages"][-3:]:  # 只保留最近3条
                session_context += f"用户：{msg.get('user', '')}\n助手：{msg.get('assistant', '')}\n"
        
        # 组合完整提示
        full_prompt = f"""{system_prompt}

{context_info}

{session_context}

用户问题：{query}

请基于以上信息，为用户提供准确、有用的回答："""
        
        return full_prompt
    
    async def _generate_llm_response(self, prompt: str) -> str:
        """调用大语言模型生成回复"""
        try:
            messages = [{"role": "user", "content": prompt}]
            
            response = self.ollama_client.chat(
                model=self.chat_model,
                messages=messages,
                options={
                    "temperature": settings.TEMPERATURE,
                    "num_predict": settings.MAX_TOKENS,
                }
            )
            
            return response['message']['content']
            
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            return "抱歉，我现在无法生成回复，请稍后再试。"
    
    def _post_process_response(
        self, 
        response: str, 
        retrieval_result: Dict[str, Any],
        original_query: str
    ) -> str:
        """后处理响应"""
        
        # 基础清理
        response = response.strip()
        
        # 根据检索方法添加特定信息
        if retrieval_result["retrieval_method"] == "exact":
            # 精确查询成功，添加可信度提示
            if "订单" in original_query and retrieval_result["documents"]:
                response += "\n\n📋 以上信息来自您的订单记录，准确可靠。"
            elif "商品" in original_query or "产品" in original_query:
                response += "\n\n🛍️ 以上是最新的商品信息。"
        
        elif retrieval_result["retrieval_method"] == "vector":
            # 向量搜索，添加知识库提示
            response += "\n\n💡 以上信息来自我们的知识库，如需更多帮助请联系人工客服。"
        
        elif retrieval_result["retrieval_method"] == "fallback":
            # fallback情况
            response = self._generate_fallback_response(original_query, retrieval_result["intent"])
        
        return response
    
    def _generate_fallback_response(self, query: str, intent: str) -> str:
        """生成兜底回复"""
        
        fallback_responses = {
            "order_status": "抱歉，我没有找到相关的订单信息。请确认您的订单号是否正确，或联系人工客服（400-123-4567）获取帮助。",
            "product_info": "抱歉，我没有找到您询问的商品信息。您可以尝试搜索具体的商品名称，或浏览我们的商品分类页面。",
            "logistics": "关于物流信息，建议您在订单详情页查看物流跟踪，或联系我们的客服团队获取最新状态。",
            "refund": "关于退款问题，请在个人中心的订单页面申请退货退款，或联系人工客服协助处理。",
            "complaint": "我们非常重视您的意见和建议。请联系我们的客服主管（400-123-4567），我们会认真处理您的反馈。"
        }
        
        return fallback_responses.get(
            intent, 
            "抱歉，我没有找到相关信息来回答您的问题。请联系人工客服（400-123-4567），我们将为您提供更详细的帮助。"
        )

    
    async def generate_response(self, request: ChatRequest) -> ChatResponse:
        start_time = time.time()
        success = False
        intent = "unknown"
        retrieval_method = "unknown"
        
        try:
            # 1. 检索相关文档
            retrieval_result = await hybrid_retriever.retrieve(
                request.query, 
                max_docs=settings.MAX_RETRIEVAL_DOCS
            )
            
            intent = retrieval_result["intent"]
            retrieval_method = retrieval_result["retrieval_method"]
            
            # 2. 构建提示词
            prompt = self._build_prompt(
                query=request.query,
                documents=retrieval_result["documents"],
                context=request.context
            )
            
            # 3. 生成回复
            response_text = await self._generate_llm_response(prompt)
            
            # 4. 后处理
            final_response = self._post_process_response(
                response_text, 
                retrieval_result,
                request.query
            )
            
            response_time = time.time() - start_time
            success = True
            
            response = ChatResponse(
                response=final_response,
                session_id=request.session_id or "default",
                intent=retrieval_result["intent"],
                confidence=retrieval_result["confidence"],
                retrieval_method=retrieval_result["retrieval_method"],
                sources=retrieval_result["sources"],
                response_time=response_time
            )
            
            # 记录指标
            metrics_collector.record_chat_request(
                intent=intent,
                retrieval_method=retrieval_method,
                duration=response_time,
                success=True
            )
            
            # LangSmith追踪
            langsmith_tracer.trace_chat_request(
                session_id=response.session_id,
                user_query=request.query,
                response=final_response,
                intent=intent,
                retrieval_method=retrieval_method,
                sources=retrieval_result["sources"],
                duration=response_time
            )
            
            return response
            
        except Exception as e:
            logger.error(f"RAG pipeline failed: {e}")
            response_time = time.time() - start_time
            
            # 记录失败指标
            metrics_collector.record_chat_request(
                intent=intent,
                retrieval_method=retrieval_method,
                duration=response_time,
                success=False
            )
            
            return ChatResponse(
                response="抱歉，我现在无法处理您的请求，请稍后再试。",
                session_id=request.session_id or "default",
                intent="error",
                confidence=0.0,
                retrieval_method="error",
                sources=[],
                response_time=response_time
            )
        
# 全局RAG管道实例
rag_pipeline = RAGPipeline()