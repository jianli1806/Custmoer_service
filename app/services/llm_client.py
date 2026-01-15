import ollama
from typing import List, Dict, Any, Optional
import logging
from app.config.settings import settings

logger = logging.getLogger(__name__)

class OllamaClient:
    def __init__(self):
        self.client = ollama.Client(host=settings.OLLAMA_BASE_URL)
        self.chat_model = settings.OLLAMA_MODEL
        self.embedding_model = settings.OLLAMA_EMBEDDING_MODEL
    
    async def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """聊天对话"""
        try:
            response = self.client.chat(
                model=self.chat_model,
                messages=messages,
                options={
                    'temperature': kwargs.get('temperature', settings.TEMPERATURE),
                    'num_predict': kwargs.get('max_tokens', settings.MAX_TOKENS),
                }
            )
            return response['message']['content']
        except Exception as e:
            logger.error(f"Ollama chat error: {e}")
            return "抱歉，我现在无法回答您的问题，请稍后再试。"
    
    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """生成文本嵌入向量"""
        try:
            embeddings = []
            for text in texts:
                response = self.client.embeddings(
                    model=self.embedding_model,
                    prompt=text
                )
                embeddings.append(response['embedding'])
            return embeddings
        except Exception as e:
            logger.error(f"Ollama embedding error: {e}")
            return []
    
    def check_health(self) -> bool:
        """检查Ollama服务健康状态"""
        try:
            models = self.client.list()
            required_models = [self.chat_model, self.embedding_model]
            available_models = [model['name'] for model in models['models']]
            
            for model in required_models:
                if model not in available_models:
                    logger.warning(f"Model {model} not found in Ollama")
                    return False
            
            return True
        except Exception as e:
            logger.error(f"Ollama health check failed: {e}")
            return False

# 全局Ollama客户端
ollama_client = OllamaClient()