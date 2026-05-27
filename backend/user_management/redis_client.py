"""
自定义Redis客户端
用于替换django-redis，提供简单可靠的Redis操作
"""
import redis
import json
import logging
import time
import uuid
from typing import Optional, Any, Union
from django.conf import settings

logger = logging.getLogger(__name__)


class RedisClient:
    """自定义Redis客户端类"""
    
    def __init__(self):
        """初始化Redis连接"""
        self._connection = None
        self._connection_pool = None
        self._connect()
    
    def _connect(self):
        """建立Redis连接"""
        try:
            # 使用settings中的Redis配置
            redis_config = getattr(settings, 'REDIS_CONFIG', {})
            
            # 创建连接池
            self._connection_pool = redis.ConnectionPool(
                host=redis_config.get('host', settings.REDIS_HOST),
                port=redis_config.get('port', int(settings.REDIS_PORT)),
                db=redis_config.get('db', int(settings.REDIS_DB)),
                password=redis_config.get('password', settings.REDIS_PASSWORD if settings.REDIS_PASSWORD else None),
                max_connections=redis_config.get('max_connections', 50),
                retry_on_timeout=redis_config.get('retry_on_timeout', True),
                socket_connect_timeout=redis_config.get('socket_connect_timeout', 5),
                socket_timeout=redis_config.get('socket_timeout', 5),
                health_check_interval=redis_config.get('health_check_interval', 30),
                decode_responses=redis_config.get('decode_responses', False),
            )
            
            # 创建Redis连接
            self._connection = redis.Redis(connection_pool=self._connection_pool)
            
            # 测试连接
            self._connection.ping()
            logger.info("Redis连接成功")
            
        except Exception as e:
            logger.error(f"Redis连接失败: {e}")
            self._connection = None
            self._connection_pool = None
    
    def _ensure_connection(self):
        """确保Redis连接可用"""
        if self._connection is None:
            self._connect()
        
        if self._connection is None:
            return False
        
        try:
            # 测试连接是否仍然有效
            self._connection.ping()
            return True
        except Exception as e:
            logger.warning(f"Redis连接已断开，尝试重连: {e}")
            self._connect()
            return self._connection is not None
    
    def set(self, key: str, value: Any, timeout: Optional[int] = None) -> bool:
        """
        设置键值对
        
        Args:
            key: 键名
            value: 值（可以是字符串、数字、字典等）
            timeout: 过期时间（秒），None表示永不过期
            
        Returns:
            bool: 设置是否成功
        """
        if not self._ensure_connection():
            logger.error("Redis连接不可用，无法设置键值")
            return False
        
        try:
            # 将值转换为JSON字符串
            if isinstance(value, (dict, list)):
                value_str = json.dumps(value, ensure_ascii=False)
            else:
                value_str = str(value)
            
            # 设置键值对
            if timeout is not None:
                result = self._connection.setex(key, timeout, value_str)
            else:
                result = self._connection.set(key, value_str)
            
            return result
            
        except Exception as e:
            logger.error(f"Redis设置键值失败: {e}")
            return False
    
    def get(self, key: str) -> Optional[Any]:
        """
        获取键值
        
        Args:
            key: 键名
            
        Returns:
            键对应的值，如果不存在返回None
        """
        if not self._ensure_connection():
            logger.error("Redis连接不可用，无法获取键值")
            return None
        
        try:
            value = self._connection.get(key)
            if value is None:
                return None
            
            # 尝试解析JSON
            try:
                return json.loads(value.decode('utf-8'))
            except (json.JSONDecodeError, UnicodeDecodeError):
                # 如果不是JSON，返回原始字符串
                return value.decode('utf-8')
                
        except Exception as e:
            logger.error(f"Redis获取键值失败: {e}")
            return None
    
    def delete(self, key: str) -> bool:
        """
        删除键
        
        Args:
            key: 键名
            
        Returns:
            bool: 删除是否成功
        """
        if not self._ensure_connection():
            logger.error("Redis连接不可用，无法删除键")
            return False
        
        try:
            result = self._connection.delete(key)
            return bool(result)
        except Exception as e:
            logger.error(f"Redis删除键失败: {e}")
            return False
    
    def exists(self, key: str) -> bool:
        """
        检查键是否存在
        
        Args:
            key: 键名
            
        Returns:
            bool: 键是否存在
        """
        if not self._ensure_connection():
            logger.error("Redis连接不可用，无法检查键")
            return False
        
        try:
            return bool(self._connection.exists(key))
        except Exception as e:
            logger.error(f"Redis检查键存在失败: {e}")
            return False
    
    def expire(self, key: str, timeout: int) -> bool:
        """
        设置键的过期时间
        
        Args:
            key: 键名
            timeout: 过期时间（秒）
            
        Returns:
            bool: 设置是否成功
        """
        if not self._ensure_connection():
            logger.error("Redis连接不可用，无法设置过期时间")
            return False
        
        try:
            return bool(self._connection.expire(key, timeout))
        except Exception as e:
            logger.error(f"Redis设置过期时间失败: {e}")
            return False
    
    def ttl(self, key: str) -> int:
        """
        获取键的剩余过期时间
        
        Args:
            key: 键名
            
        Returns:
            int: 剩余过期时间（秒），-1表示永不过期，-2表示键不存在
        """
        if not self._ensure_connection():
            logger.error("Redis连接不可用，无法获取TTL")
            return -2
        
        try:
            return self._connection.ttl(key)
        except Exception as e:
            logger.error(f"Redis获取TTL失败: {e}")
            return -2
    
    def flushdb(self) -> bool:
        """
        清空当前数据库
        
        Returns:
            bool: 清空是否成功
        """
        if not self._ensure_connection():
            logger.error("Redis连接不可用，无法清空数据库")
            return False
        
        try:
            self._connection.flushdb()
            return True
        except Exception as e:
            logger.error(f"Redis清空数据库失败: {e}")
            return False
    
    def close(self):
        """关闭Redis连接"""
        if self._connection:
            try:
                self._connection.close()
                logger.info("Redis连接已关闭")
            except Exception as e:
                logger.error(f"关闭Redis连接失败: {e}")

    def acquire_lock(
        self,
        key: str,
        ttl_seconds: int = 10,
        wait_timeout_seconds: float = 3,
        retry_interval_seconds: float = 0.05,
    ) -> Optional[str]:
        if not self._ensure_connection():
            return None

        token = uuid.uuid4().hex
        deadline = time.time() + wait_timeout_seconds

        while True:
            try:
                ok = self._connection.set(key, token, nx=True, ex=ttl_seconds)
                if ok:
                    return token
            except Exception as e:
                logger.error(f"Redis获取锁失败: {e}")
                return None

            if time.time() >= deadline:
                return None

            time.sleep(retry_interval_seconds)

    def release_lock(self, key: str, token: str) -> bool:
        if not self._ensure_connection():
            return False

        try:
            script = (
                "if redis.call('get', KEYS[1]) == ARGV[1] then "
                "return redis.call('del', KEYS[1]) "
                "else return 0 end"
            )
            result = self._connection.eval(script, 1, key, token)
            return bool(result)
        except Exception as e:
            logger.error(f"Redis释放锁失败: {e}")
            return False


# 创建全局Redis客户端实例
redis_client = RedisClient()


def get_redis_client() -> RedisClient:
    """获取Redis客户端实例"""
    return redis_client
