from fastapi import FastAPI
from redis import asyncio as aioredis
from redis.exceptions import AuthenticationError, RedisError
from redis.exceptions import TimeoutError as RedisTimeoutError

from config.database import AsyncSessionLocal
from config.env import RedisConfig
from module_admin.service.config_service import ConfigService
from module_admin.service.dict_service import DictDataService
from utils.log_util import logger


class MockRedis:
    """
    模拟Redis类，用于在禁用Redis时提供兼容性
    """

    def __init__(self):
        self._data = {}

    async def ping(self):
        return True

    async def get(self, key):
        return self._data.get(key)

    async def set(self, key, value, ex=None):
        self._data[key] = value

    async def delete(self, *keys):
        count = 0
        for key in keys:
            if key in self._data:
                del self._data[key]
                count += 1
        return count

    async def keys(self, pattern="*"):
        import fnmatch
        result = []
        for key in self._data.keys():
            if fnmatch.fnmatch(key, pattern):
                result.append(key)
        return result

    async def close(self):
        pass

    async def info(self, section=None):
        return {"redis_version": "mock", "connected_clients": 0}

    async def dbsize(self):
        return len(self._data)


class RedisUtil:
    """
    Redis相关方法
    """

    @classmethod
    async def create_redis_pool(cls):
        """
        应用启动时初始化redis连接

        :return: Redis连接对象或模拟Redis对象
        """
        if not RedisConfig.redis_enabled:
            logger.info('️️️⚠️️ Redis已禁用，使用模拟Redis')
            return MockRedis()

        try:
            redis = aioredis.from_url(
                f"redis://{RedisConfig.redis_username}:{RedisConfig.redis_password}@{RedisConfig.redis_host}:{RedisConfig.redis_port}/{RedisConfig.redis_database}",
                encoding="utf-8",
                decode_responses=True
            )
            await redis.ping()
            logger.info('✅️ Redis连接成功')
            return redis
        except Exception as e:
            logger.error(f'❌ Redis连接失败: {e}')
            logger.info('️️️⚠️️ 切换到模拟Redis模式')
            return MockRedis()

    @classmethod
    async def close_redis_pool(cls, app: FastAPI) -> None:
        """
        应用关闭时关闭redis连接

        :param app: fastapi对象
        :return:
        """
        if hasattr(app.state, 'redis'):
            # 如果是 MockRedis 实例，则调用其 close 方法，否则调用 aclose
            if isinstance(app.state.redis, MockRedis):
                await app.state.redis.close()
            else:
                await app.state.redis.aclose()  # 使用 aclose() 方法关闭异步 Redis 连接
        logger.info('✅️ 关闭redis连接成功')

    @classmethod
    async def init_sys_dict(cls, redis) -> None:
        """
        应用启动时缓存字典表

        :param redis: redis对象
        :return:
        """
        async with AsyncSessionLocal() as session:
            await DictDataService.init_cache_sys_dict_services(session, redis)
        logger.info('✅️ 字典缓存初始化完成')

    @classmethod
    async def init_sys_config(cls, redis) -> None:
        """
        应用启动时缓存参数配置表

        :param redis: redis对象
        :return:
        """
        async with AsyncSessionLocal() as session:
            await ConfigService.init_cache_sys_config_services(session, redis)
        logger.info('✅️ 参数配置缓存初始化完成')
