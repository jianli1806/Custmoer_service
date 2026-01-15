from typing import List, Optional, Dict, Any
import logging
from app.data.models import Document, OrderInfo, ProductInfo
from app.data.database import order_repo, product_repo
from app.data.vector_store import vector_store
from app.retrieval.intent_classifier import intent_classifier, Intent
from app.retrieval.cache_manager import cache_manager

logger = logging.getLogger(__name__)

class HybridRetriever:
    """混合检索器：精确查询 + 模糊检索"""
    
    def __init__(self):
        self.db_retrievers = {
            Intent.ORDER_STATUS: self._retrieve_order_info,
            Intent.PRODUCT_INFO: self._retrieve_product_info,
            Intent.LOGISTICS: self._retrieve_order_info,  # 物流也查询订单信息
        }
    
    async def retrieve(self, query: str, max_docs: int = 5) -> Dict[str, Any]:
        """
        混合检索主方法
        
        Args:
            query: 用户查询
            max_docs: 最大返回文档数
            
        Returns:
            Dict包含检索结果和元信息
        """
        try:
            # 1. 检查缓存
            cached_result = await cache_manager.get_query_result(query)
            if cached_result:
                logger.info("Retrieved result from cache")
                return cached_result
            
            # 2. 意图识别
            intent, confidence = await intent_classifier.classify(query)
            entities = intent_classifier.extract_entities(query, intent)
            
            result = {
                "documents": [],
                "intent": intent,
                "confidence": confidence,
                "entities": entities,
                "retrieval_method": "unknown",
                "sources": []
            }
            
            # 3. 精确查询 (数据库)
            if intent in self.db_retrievers and confidence > 0.3:
                db_results = await self.db_retrievers[intent](query, entities)
                if db_results:
                    result["documents"] = db_results["documents"]
                    result["retrieval_method"] = "exact"
                    result["sources"] = db_results.get("sources", [])
                    
                    # 缓存结果
                    await cache_manager.set_query_result(query, result, intent)
                    logger.info(f"Exact retrieval successful for intent: {intent}")
                    return result
            
            # 4. 模糊检索 (向量搜索)
            vector_results = await self._retrieve_vector_documents(query, max_docs)
            if vector_results:
                result["documents"] = vector_results
                result["retrieval_method"] = "vector"
                result["sources"] = [{"type": "knowledge_base", "method": "vector_search"}]
                
                # 缓存结果
                await cache_manager.set_query_result(query, result, intent)
                logger.info("Vector retrieval successful")
                return result
            
            # 5. 如果都没找到，返回默认回复
            result["retrieval_method"] = "fallback"
            logger.warning(f"No relevant documents found for query: {query}")
            
            return result
            
        except Exception as e:
            logger.error(f"Hybrid retrieval failed: {e}")
            return {
                "documents": [],
                "intent": Intent.UNKNOWN,
                "confidence": 0.0,
                "entities": {},
                "retrieval_method": "error",
                "sources": []
            }
    
    async def _retrieve_order_info(self, query: str, entities: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """检索订单信息"""
        try:
            order_number = entities.get("order_number")
            if not order_number:
                return None
            
            order_info = await order_repo.get_order_by_number(order_number)
            if not order_info:
                return None
            
            # 构造文档
            order_doc = Document(
                content=f"订单号: {order_info.order_number}\n"
                       f"订单状态: {order_info.status}\n"
                       f"订单金额: ¥{order_info.total_amount}\n"
                       f"下单时间: {order_info.created_at.strftime('%Y-%m-%d %H:%M:%S')}",
                metadata={
                    "type": "order",
                    "order_number": order_info.order_number,
                    "status": order_info.status,
                    "amount": order_info.total_amount
                },
                score=1.0
            )
            
            return {
                "documents": [order_doc],
                "sources": [{"type": "database", "table": "orders", "order_number": order_number}]
            }
            
        except Exception as e:
            logger.error(f"Failed to retrieve order info: {e}")
            return None
    
    async def _retrieve_product_info(self, query: str, entities: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """检索商品信息"""
        try:
            product_name = entities.get("product_name", "")
            
            # 使用商品名称或查询内容搜索
            search_keyword = product_name if product_name else query
            products = await product_repo.search_products(search_keyword)
            
            if not products:
                return None
            
            # 构造商品文档
            product_docs = []
            for product in products:
                doc = Document(
                    content=f"商品名称: {product.name}\n"
                           f"商品类别: {product.category}\n"
                           f"商品价格: ¥{product.price}\n"
                           f"库存数量: {product.stock}\n"
                           f"商品描述: {product.description}",
                    metadata={
                        "type": "product",
                        "name": product.name,
                        "category": product.category,
                        "price": product.price,
                        "stock": product.stock
                    },
                    score=1.0
                )
                product_docs.append(doc)
            
            return {
                "documents": product_docs,
                "sources": [{"type": "database", "table": "products", "keyword": search_keyword}]
            }
            
        except Exception as e:
            logger.error(f"Failed to retrieve product info: {e}")
            return None
    
    async def _retrieve_vector_documents(self, query: str, max_docs: int = 5) -> List[Document]:
        """向量检索文档"""
        try:
            # 检查向量搜索缓存
            cached_vector_results = await cache_manager.get_vector_search_result(query, max_docs)
            if cached_vector_results:
                return [Document(**doc) for doc in cached_vector_results]
            
            # 执行向量搜索
            documents = await vector_store.similarity_search(query, k=max_docs)
            
            # 缓存向量搜索结果
            if documents:
                serializable_docs = [doc.dict() for doc in documents]
                await cache_manager.set_vector_search_result(query, serializable_docs, max_docs)
            
            return documents
            
        except Exception as e:
            logger.error(f"Vector document retrieval failed: {e}")
            return []

# 全局混合检索器实例
hybrid_retriever = HybridRetriever()