import chromadb
from chromadb.config import Settings as ChromaSettings
from typing import List, Dict, Any, Optional
import logging
import asyncio
from concurrent.futures import ThreadPoolExecutor
import ollama
from app.config.settings import settings
from app.data.models import Document

logger = logging.getLogger(__name__)

class VectorStore:
    def __init__(self):
        self.client = None
        self.collection = None
        self.ollama_client = None
        self.executor = ThreadPoolExecutor(max_workers=4)
    
    async def initialize(self):
        """初始化向量数据库"""
        try:
            # 初始化ChromaDB客户端
            self.client = chromadb.PersistentClient(
                path=settings.CHROMA_PERSIST_DIR,
                settings=ChromaSettings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # 获取或创建集合
            self.collection = self.client.get_or_create_collection(
                name="customer_service_docs",
                metadata={"hnsw:space": "cosine"}
            )
            
            # 初始化Ollama客户端
            self.ollama_client = ollama.Client(host=settings.OLLAMA_BASE_URL)
            
            logger.info("Vector store initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize vector store: {e}")
            raise
    
    async def _generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """使用Ollama生成嵌入向量"""
        try:
            embeddings = []
            loop = asyncio.get_event_loop()
            
            for text in texts:
                embedding_result = await loop.run_in_executor(
                    self.executor,
                    lambda t: self.ollama_client.embeddings(model=settings.OLLAMA_EMBEDDING_MODEL, prompt=t),
                    text
                )
                embeddings.append(embedding_result['embedding'])
            
            return embeddings
        except Exception as e:
            logger.error(f"Failed to generate embeddings: {e}")
            return []
    
    async def add_documents(self, documents: List[Document]) -> None:
        """添加文档到向量数据库"""
        if not documents:
            return
        
        try:
            # 准备数据
            texts = [doc.content for doc in documents]
            metadatas = [doc.metadata for doc in documents]
            ids = [f"doc_{i}_{hash(doc.content) % 1000000}" for i, doc in enumerate(documents)]
            
            print(f"准备添加 {len(texts)} 个文档...")
            
            # 生成嵌入向量
            embeddings = await self._generate_embeddings(texts)
            
            if not embeddings:
                logger.error("Failed to generate embeddings for documents")
                return
            
            print(f"生成了 {len(embeddings)} 个嵌入向量，每个维度: {len(embeddings[0])}")
            
            # 添加到集合 - 修复参数顺序
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                self.executor,
                lambda: self.collection.add(
                    ids=ids,
                    embeddings=embeddings,
                    metadatas=metadatas,
                    documents=texts
                )
            )
            
            logger.info(f"Added {len(documents)} documents to vector store")
            
        except Exception as e:
            logger.error(f"Failed to add documents: {e}")
            raise
    
    async def similarity_search(
        self, 
        query: str, 
        k: int = 5,
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[Document]:
        """向量相似度搜索"""
        try:
            # 生成查询嵌入
            query_embeddings = await self._generate_embeddings([query])
            if not query_embeddings:
                logger.error("Failed to generate query embedding")
                return []
            
            # 执行搜索
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                self.executor,
                lambda: self.collection.query(
                    query_embeddings=query_embeddings,
                    n_results=k,
                    where=filter_dict
                )
            )
            
            # 转换结果
            documents = []
            if results['documents'] and results['documents'][0]:
                for i in range(len(results['documents'][0])):
                    doc = Document(
                        content=results['documents'][0][i],
                        metadata=results['metadatas'][0][i] if results['metadatas'] and results['metadatas'][0] else {},
                        score=1 - results['distances'][0][i] if results['distances'] and results['distances'][0] else 0.0
                    )
                    documents.append(doc)
            
            # 过滤低相似度文档
            filtered_docs = [
                doc for doc in documents 
                if doc.score >= settings.SIMILARITY_THRESHOLD
            ]
            
            logger.info(f"Vector search returned {len(filtered_docs)} relevant documents")
            return filtered_docs
            
        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            return []
    
    async def get_collection_stats(self) -> Dict[str, Any]:
        """获取集合统计信息"""
        try:
            count = await asyncio.get_event_loop().run_in_executor(
                self.executor,
                self.collection.count
            )
            return {
                "document_count": count,
                "embedding_model": settings.OLLAMA_EMBEDDING_MODEL,
                "similarity_threshold": settings.SIMILARITY_THRESHOLD
            }
        except Exception as e:
            logger.error(f"Failed to get collection stats: {e}")
            return {}
    
    async def clear_collection(self):
        """清空集合（用于测试）"""
        try:
            await asyncio.get_event_loop().run_in_executor(
                self.executor,
                lambda: self.collection.delete()
            )
            logger.info("Collection cleared")
        except Exception as e:
            logger.error(f"Failed to clear collection: {e}")
    
    async def close(self):
        """关闭向量存储"""
        if self.executor:
            self.executor.shutdown(wait=True)
        logger.info("Vector store closed")

# 全局向量存储实例
vector_store = VectorStore()

class DocumentLoader:
    """文档加载器"""
    
    @staticmethod
    async def load_faq_documents() -> List[Document]:
        """从数据库加载FAQ文档"""
        from app.data.database import faq_repo
        
        documents = []
        try:
            faqs = await faq_repo.get_all_faqs()
            
            for faq in faqs:
                doc = Document(
                    content=f"问题: {faq.question}\n答案: {faq.answer}",
                    metadata={
                        "id": str(faq.id),  # 确保ID是字符串
                        "category": faq.category,
                        "priority": faq.priority,
                        "type": "faq",
                        "question": faq.question,
                        "answer": faq.answer
                    }
                )
                documents.append(doc)
            
            logger.info(f"Loaded {len(documents)} FAQ documents")
            return documents
            
        except Exception as e:
            logger.error(f"Failed to load FAQ documents: {e}")
            return []