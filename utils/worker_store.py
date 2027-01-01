"""服务节点缓存：从服务心跳写入 Redis 并按超时自动过期，主服务与从服务节点信息缓存在 Redis 供轮询读取"""
import json
import logging

import settings
from .redis_client import get_redis

logger = logging.getLogger(__name__)

_NODE_FIELDS = (                                                               # 列表缓存只存基础类型字段，避免 JSON 无法序列化时间
    "id", "name", "service_type", "ip", "port", "machine_code", "is_active",
    "max_concurrency", "running_tasks", "weight",
    "os_name", "cpu_cores", "memory_total", "disk_total", "version",
)


def heartbeat_key(ip: str, port: int) -> str:
    """从服务心跳键：一台实例一个键，键名即地址"""
    return f"{settings.WORKER_HEARTBEAT_KEY_PREFIX}{ip}:{port}"


async def save_worker_heartbeat(ip: str, port: int, payload: dict) -> bool:
    """写入一条从服务心跳，过期时间即心跳超时，进程退出后键自动消失

    用 SET 加过期一次完成，不需要先查再改；存活判定因此完全交给 Redis 服务端。
    """
    try:
        await get_redis().set(
            heartbeat_key(ip, port),
            json.dumps(payload, ensure_ascii=False),
            ex=settings.HEARTBEAT_TIMEOUT_SECONDS,
        )
    except Exception as exc:                                                   # noqa: BLE001
        logger.warning("从服务心跳写入 Redis 失败 | 地址=%s:%s 错误=%s", ip, port, exc)
        return False
    return True


async def load_worker_heartbeats(nodes: list) -> dict[str, dict]:
    """批量读取各节点的心跳，返回键为地址的字典；无心跳的节点不出现在结果中"""
    keys = [heartbeat_key(node.ip, node.port) for node in nodes]
    if not keys:
        return {}
    try:
        values = await get_redis().mget(keys)
    except Exception as exc:                                                   # noqa: BLE001
        logger.warning("从服务心跳批量读取 Redis 失败 | 数量=%s 错误=%s", len(keys), exc)
        return {}
    heartbeats: dict[str, dict] = {}
    for key, raw in zip(keys, values):
        if not raw:
            continue
        try:
            heartbeats[key] = json.loads(raw)
        except (TypeError, ValueError) as exc:
            logger.warning("从服务心跳条目解析失败，已跳过 | 键=%s 错误=%s", key, exc)
    return heartbeats


async def _query_worker_nodes() -> list:
    """查库取出全部已注册的从服务节点"""
    from db_models import Machine

    return list(await Machine.filter(service_type=Machine.SERVICE_WORKER))


async def load_worker_nodes() -> list:
    """从服务节点列表：优先读 Redis 缓存，未命中则查库并回写

    列表是热点数据且变更极少，缓存后高频轮询不再打库；
    Redis 不可用时直接查库，保证接口仍能返回数据。
    """
    from db_models import Machine

    try:
        cached = await get_redis().get(settings.WORKER_NODES_KEY)
    except Exception as exc:                                                   # noqa: BLE001
        logger.warning("从服务列表缓存读取失败，回退查库 | 错误=%s", exc)
        return await _query_worker_nodes()

    if cached:
        try:
            rows = json.loads(cached)
        except (TypeError, ValueError) as exc:
            logger.warning("从服务列表缓存解析失败，回退查库 | 错误=%s", exc)
            rows = None
        if rows:
            return [Machine(**row) for row in rows]

    nodes = await _query_worker_nodes()
    if nodes:
        payload = json.dumps(
            [{field: getattr(node, field) for field in _NODE_FIELDS} for node in nodes],
            ensure_ascii=False,
        )
        try:
            await get_redis().set(settings.WORKER_NODES_KEY, payload, ex=settings.WORKER_NODES_CACHE_SECONDS)
        except Exception as exc:                                               # noqa: BLE001
            logger.warning("从服务列表缓存写入失败 | 错误=%s", exc)
    return nodes


async def invalidate_worker_nodes() -> None:
    """清除从服务列表缓存，节点新增或下线后调用以立即生效"""
    try:
        await get_redis().delete(settings.WORKER_NODES_KEY)
    except Exception as exc:                                                   # noqa: BLE001
        logger.warning("从服务列表缓存清除失败 | 错误=%s", exc)
    return None


async def _query_master_node():
    """查库取出已登记的主服务节点"""
    from db_models import Machine

    return await Machine.filter(service_type=Machine.SERVICE_MASTER).first()


async def save_master_node(node) -> None:
    """把主服务节点写入缓存：首次查库后回写一次，此后轮询只读 Redis"""
    payload = json.dumps(
        {field: getattr(node, field) for field in _NODE_FIELDS},
        ensure_ascii=False,
    )
    try:
        await get_redis().set(
            settings.MASTER_NODE_KEY,
            payload,
            ex=settings.MASTER_NODE_CACHE_SECONDS,
        )
    except Exception as exc:                                                   # noqa: BLE001
        logger.warning("主服务节点缓存写入失败 | 错误=%s", exc)
    return None


async def load_master_node():
    """主服务节点：优先读 Redis 缓存，未命中则查库并回写

    节点信息几乎恒定且每次轮询都要用，缓存后轮询接口不再打库；
    Redis 不可用时直接查库，保证接口仍能返回数据。
    """
    from db_models import Machine

    try:
        cached = await get_redis().get(settings.MASTER_NODE_KEY)
    except Exception as exc:                                                   # noqa: BLE001
        logger.warning("主服务节点缓存读取失败，回退查库 | 错误=%s", exc)
        return await _query_master_node()

    if cached:
        try:
            row = json.loads(cached)
        except (TypeError, ValueError) as exc:
            logger.warning("主服务节点缓存解析失败，回退查库 | 错误=%s", exc)
            row = None
        if row:
            return Machine(**row)

    node = await _query_master_node()
    if node is not None:
        await save_master_node(node)
    return node