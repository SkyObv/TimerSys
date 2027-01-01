"""Redis 客户端：全局连接池，主服务与子服务共用"""
import logging

from redis.asyncio import ConnectionPool, Redis

import settings

logger = logging.getLogger(__name__)

_pool: ConnectionPool | None = None                                            # 全局连接池，进程内复用


def get_pool() -> ConnectionPool:
    """获取全局连接池，首次调用时按配置创建

    连接池本身不建立连接，连接在真正发起命令时才按需创建并复用。
    """
    global _pool
    if _pool is None:
        _pool = ConnectionPool(**settings.REDIS_CONFIG)
        logger.debug(
            "Redis 连接池已创建 | 地址=%s:%s db=%s 最大连接=%s",
            settings.REDIS_CONFIG["host"], settings.REDIS_CONFIG["port"],
            settings.REDIS_CONFIG["db"], settings.REDIS_CONFIG["max_connections"],
        )
    return _pool


def get_redis() -> Redis:
    """从连接池取一个 Redis 客户端，可直接 await 执行命令

    客户端只是连接池的轻量外壳，用完无需关闭；连接执行完命令即归还池中。
    """
    return Redis(connection_pool=get_pool())


async def init_redis() -> bool:
    """启动时校验 Redis 连通性，失败仅告警不阻断服务启动"""
    client = get_redis()
    try:
        await client.ping()
    except Exception as exc:                                                    # noqa: BLE001
        logger.warning(
            "Redis 连接失败 | 地址=%s:%s 错误=%s",
            settings.REDIS_CONFIG["host"], settings.REDIS_CONFIG["port"], exc,
        )
        return False
    logger.info(
        "Redis 连接池就绪 | 地址=%s:%s db=%s 最大连接=%s",
        settings.REDIS_CONFIG["host"], settings.REDIS_CONFIG["port"],
        settings.REDIS_CONFIG["db"], settings.REDIS_CONFIG["max_connections"],
    )
    return True


async def close_redis() -> None:
    """关闭连接池，释放全部连接"""
    global _pool
    if _pool is None:
        return None
    await _pool.disconnect()
    _pool = None
    logger.info("Redis 连接池已关闭")
    return None