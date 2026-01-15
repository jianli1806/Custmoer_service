import redis.asyncio as redis
import json
import pickle
from typing import Any, Optional, List, Dict
import logging
from datetime import datetime, timedelta
import hashlib
from app.config.settings import settings

logger = logging.getLogger(__name__)

class CacheManager:
    def __init__(self):
        self.redis_client = None
        self.local_cache = {}
        self.local_cache_size = 0
        self.max_local_cache_size = settings.CACHE_SIZE
    
    async def initialize(self):
        """初始化缓存管理器"""
        try:
            self.redis_client = redis.from_url(
                settings.REDIS_URL,
                decode_responses=False,  # 处理二进制数据
                socket_timeout=5,
                socket_connect_timeout=5,
                health_check_interval=30
            )
            
            # 测试连接
            await self.redis_client.ping()
            logger.info("Cache manager initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize cache manager: {e}")
            # 即使Redis连接失败，也继续使用本地缓存
            pass
    
    def _generate_cache_key(self, prefix: str, data: Any) -> str:
        """生成缓存键"""
        if isinstance(data, str):
            key_data = data
        else:
            key_data = str(data)
        
        # 使用MD5生成固定长度的键
        hash_key = hashlib.md5(key_data.encode()).hexdigest()
        return f"{prefix}:{hash_key}"
    
    async def get_query_result(self, query: str, intent: str = None) -> Optional[Dict[str, Any]]:
        """获取查询结果缓存"""
        try:
            cache_key = self._generate_cache_key("query", f"{query}:{intent}")
            
            # 先检查本地缓存
            if cache_key in self.local_cache:
                result = self.local_cache[cache_key]
                logger.debug(f"Cache hit (local): {cache_key}")
                return result
            
            # 检查Redis缓存
            if self.redis_client:
                cached_data = await self.redis_client.get(cache_key)
                if cached_data:
                    result = pickle.loads(cached_data)
                    # 同步到本地缓存
                    self._add_to_local_cache(cache_key, result)
                    logger.debug(f"Cache hit (redis): {cache_key}")
                    return result
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get query result from cache: {e}")
            return None
    
    async def set_query_result(
        self, 
        query: str, 
        result: Dict[str, Any], 
        intent: str = None,
        ttl: int = None
    ):
        """设置查询结果缓存"""
        try:
            cache_key = self._generate_cache_key("query", f"{query}:{intent}")
            ttl = ttl or settings.REDIS_TTL
            
            # 保存到本地缓存
            self._add_to_local_cache(cache_key, result)
            
            # 保存到Redis
            if self.redis_client:
                serialized_data = pickle.dumps(result)
                await self.redis_client.setex(cache_key, ttl, serialized_data)
                logger.debug(f"Cached query result: {cache_key}")
            
        except Exception as e:
            logger.error(f"Failed to set query result cache: {e}")
    
    async def get_vector_search_result(self, query: str, k: int = 5) -> Optional[List[Dict[str, Any]]]:
        """获取向量搜索结果缓存"""
        try:
            cache_key = self._generate_cache_key("vector", f"{query}:{k}")
            
            # 先检查本地缓存
            if cache_key in self.local_cache:
                logger.debug(f"Vector cache hit (local): {cache_key}")
                return self.local_cache[cache_key]
            
            # 检查Redis缓存
            if self.redis_client:
                cached_data = await self.redis_client.get(cache_key)
                if cached_data:
                    result = pickle.loads(cached_data)
                    self._add_to_local_cache(cache_key, result)
                    logger.debug(f"Vector cache hit (redis): {cache_key}")
                    return result
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get vector search result from cache: {e}")
            return None
    
    async def set_vector_search_result(
        self, 
        query: str, 
        result: List[Dict[str, Any]], 
        k: int = 5,
        ttl: int = None
    ):
        """设置向量搜索结果缓存"""
        try:
            cache_key = self._generate_cache_key("vector", f"{query}:{k}")
            ttl = ttl or settings.REDIS_TTL
            
            # 保存到本地缓存
            self._add_to_local_cache(cache_key, result)
            
            # 保存到Redis
            if self.redis_client:
                serialized_data = pickle.dumps(result)
                await self.redis_client.setex(cache_key, ttl, serialized_data)
                logger.debug(f"Cached vector search result: {cache_key}")
            
        except Exception as e:
            logger.error(f"Failed to set vector search result cache: {e}")
    
    def _add_to_local_cache(self, key: str, value: Any):
        """添加到本地缓存"""
        # 如果缓存已满，删除最旧的条目
        if self.local_cache_size >= self.max_local_cache_size:
            # 简单的FIFO策略
            oldest_key = next(iter(self.local_cache))
            del self.local_cache[oldest_key]
            self.local_cache_size -= 1
        
        self.local_cache[key] = value
        self.local_cache_size += 1
    
    async def clear_cache(self, pattern: str = None):
        """清理缓存"""
        try:
            # 清理本地缓存
            if pattern:
                keys_to_delete = [k for k in self.local_cache.keys() if pattern in k]
                for key in keys_to_delete:
                    del self.local_cache[key]
                    self.local_cache_size -= 1
            else:
                self.local_cache.clear()
                self.local_cache_size = 0
            
            # 清理Redis缓存
            if self.redis_client and pattern:
                keys = await self.redis_client.keys(f"*{pattern}*")
                if keys:
                    await self.redis_client.delete(*keys)
            elif self.redis_client and not pattern:
                await self.redis_client.flushdb()
            
            logger.info(f"Cache cleared for pattern: {pattern}")
            
        except Exception as e:
            logger.error(f"Failed to clear cache: {e}")
    
    async def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        stats = {
            "local_cache_size": self.local_cache_size,
            "local_cache_max": self.max_local_cache_size,
            "redis_connected": self.redis_client is not None
        }
        
        try:
            if self.redis_client:
                redis_info = await self.redis_client.info()
                stats["redis_used_memory"] = redis_info.get("used_memory_human", "N/A")
                stats["redis_connected_clients"] = redis_info.get("connected_clients", 0)
        except:
            stats["redis_connected"] = False
        
        return stats
    
    async def close(self):
        """关闭缓存连接"""
        if self.redis_client:
            await self.redis_client.close()
        logger.info("Cache manager closed")

# 全局缓存管理器实例
cache_manager = CacheManager()