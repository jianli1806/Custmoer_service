from prometheus_client import Counter, Histogram, Gauge, Info
import time
import logging
from typing import Dict, Any
from app.config.settings import settings

logger = logging.getLogger(__name__)

# 业务指标
CHAT_REQUESTS_TOTAL = Counter(
    'chat_requests_total',
    'Total chat requests',
    ['intent', 'retrieval_method', 'status']
)

CHAT_REQUEST_DURATION = Histogram(
    'chat_request_duration_seconds',
    'Chat request processing time',
    ['intent', 'retrieval_method'],
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0]
)

RETRIEVAL_SUCCESS_RATE = Gauge(
    'retrieval_success_rate',
    'Retrieval success rate by method',
    ['method']
)

VECTOR_DB_DOCUMENTS = Gauge(
    'vector_db_documents_total',
    'Total documents in vector database'
)

CACHE_HIT_RATE = Gauge(
    'cache_hit_rate',
    'Cache hit rate',
    ['cache_type']
)

# 系统指标
SYSTEM_INFO = Info(
    'system_info',
    'System information'
)

DATABASE_CONNECTIONS = Gauge(
    'database_connections_active',
    'Active database connections'
)

OLLAMA_MODEL_INFO = Info(
    'ollama_model_info',
    'Ollama model information'
)

class MetricsCollector:
    """指标收集器"""
    
    def __init__(self):
        self.chat_stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'by_intent': {},
            'by_method': {}
        }
        
        # 设置系统信息
        SYSTEM_INFO.info({
            'version': settings.VERSION,
            'app_name': settings.APP_NAME,
            'ollama_model': settings.OLLAMA_MODEL,
            'embedding_model': settings.OLLAMA_EMBEDDING_MODEL
        })
    
    def record_chat_request(
        self,
        intent: str,
        retrieval_method: str,
        duration: float,
        success: bool = True
    ):
        """记录聊天请求指标"""
        try:
            status = 'success' if success else 'failed'
            
            # 更新Prometheus指标
            CHAT_REQUESTS_TOTAL.labels(
                intent=intent,
                retrieval_method=retrieval_method,
                status=status
            ).inc()
            
            if success:
                CHAT_REQUEST_DURATION.labels(
                    intent=intent,
                    retrieval_method=retrieval_method
                ).observe(duration)
            
            # 更新内部统计
            self.chat_stats['total_requests'] += 1
            if success:
                self.chat_stats['successful_requests'] += 1
            else:
                self.chat_stats['failed_requests'] += 1
            
            # 按意图统计
            if intent not in self.chat_stats['by_intent']:
                self.chat_stats['by_intent'][intent] = {'count': 0, 'success': 0}
            self.chat_stats['by_intent'][intent]['count'] += 1
            if success:
                self.chat_stats['by_intent'][intent]['success'] += 1
            
            # 按检索方法统计
            if retrieval_method not in self.chat_stats['by_method']:
                self.chat_stats['by_method'][retrieval_method] = {'count': 0, 'success': 0}
            self.chat_stats['by_method'][retrieval_method]['count'] += 1
            if success:
                self.chat_stats['by_method'][retrieval_method]['success'] += 1
            
            # 更新成功率指标
            for method, stats in self.chat_stats['by_method'].items():
                if stats['count'] > 0:
                    success_rate = stats['success'] / stats['count']
                    RETRIEVAL_SUCCESS_RATE.labels(method=method).set(success_rate)
            
        except Exception as e:
            logger.error(f"Failed to record chat request metrics: {e}")
    
    async def update_system_metrics(self):
        """更新系统指标"""
        try:
            # 更新向量数据库文档数量
            from app.data.vector_store import vector_store
            stats = await vector_store.get_collection_stats()
            doc_count = stats.get('document_count', 0)
            VECTOR_DB_DOCUMENTS.set(doc_count)
            
            # 更新缓存命中率
            from app.retrieval.cache_manager import cache_manager
            cache_stats = await cache_manager.get_cache_stats()
            
            # 这里可以添加更多系统指标的收集
            logger.debug("System metrics updated successfully")
            
        except Exception as e:
            logger.error(f"Failed to update system metrics: {e}")
    
    def get_stats_summary(self) -> Dict[str, Any]:
        """获取统计摘要"""
        total = self.chat_stats['total_requests']
        if total == 0:
            return {'total_requests': 0, 'success_rate': 0.0}
        
        success_rate = self.chat_stats['successful_requests'] / total
        
        return {
            'total_requests': total,
            'success_rate': success_rate,
            'by_intent': self.chat_stats['by_intent'],
            'by_method': self.chat_stats['by_method']
        }

# 全局指标收集器
metrics_collector = MetricsCollector()