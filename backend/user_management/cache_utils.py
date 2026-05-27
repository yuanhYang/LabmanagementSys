"""
缓存工具类
提供与Django cache兼容的接口，使用自定义Redis客户端
"""
import logging
from typing import Optional, Any
from .redis_client import get_redis_client

logger = logging.getLogger(__name__)


class CacheUtils:
    """缓存工具类，提供与Django cache兼容的接口"""
    
    def __init__(self):
        self.redis_client = get_redis_client()
    
    def set(self, key: str, value: Any, timeout: Optional[int] = None) -> bool:
        """
        设置缓存
        
        Args:
            key: 缓存键
            value: 缓存值
            timeout: 过期时间（秒），None表示永不过期
            
        Returns:
            bool: 设置是否成功
        """
        return self.redis_client.set(key, value, timeout)
    
    def get(self, key: str) -> Optional[Any]:
        """
        获取缓存
        
        Args:
            key: 缓存键
            
        Returns:
            缓存值，如果不存在返回None
        """
        return self.redis_client.get(key)
    
    def delete(self, key: str) -> bool:
        """
        删除缓存
        
        Args:
            key: 缓存键
            
        Returns:
            bool: 删除是否成功
        """
        return self.redis_client.delete(key)
    
    def exists(self, key: str) -> bool:
        """
        检查缓存是否存在
        
        Args:
            key: 缓存键
            
        Returns:
            bool: 缓存是否存在
        """
        return self.redis_client.exists(key)
    
    def expire(self, key: str, timeout: int) -> bool:
        """
        设置缓存过期时间
        
        Args:
            key: 缓存键
            timeout: 过期时间（秒）
            
        Returns:
            bool: 设置是否成功
        """
        return self.redis_client.expire(key, timeout)


# 创建全局缓存工具实例
cache_utils = CacheUtils()


def get_cache() -> CacheUtils:
    """获取缓存工具实例"""
    return cache_utils


# 为了兼容现有代码，提供cache对象
cache = cache_utils
