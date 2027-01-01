"""从服务生命周期：启动登记执行器节点并启动定时器，关闭时依次停止定时器与释放资源

从服务只做执行，不提供页面与登录接口；节点信息写入共用的 machine_info 表，
主服务的服务器管理页据此展示执行器列表。
心跳上报与性能采样都由本进程内的定时器驱动，从服务部署形态为单个进程。
性能采样需要写 Redis，因此从服务也建立 Redis 连接；连不上时仅告警，
采样自动跳过，不影响节点登记与心跳上报。
"""
import logging
from contextlib import asynccontextmanager
from datetime import datetime

import settings
from utils import close_redis, init_redis, utc_now
from utils.system_info import collect_system_info, get_hostname, resolve_service_ip
from worker.scheduler_task import close_client, shutdown_scheduler, start_scheduler

logger = logging.getLogger(__name__)

_SERVICE_STARTED_AT: datetime | None = None                                    # 从服务进程启动时间，启动初始化时写入


def get_service_started_at() -> datetime | None:
    """从服务进程启动时间，未启动时返回 None"""
    return _SERVICE_STARTED_AT


def _resolve_node_ip() -> str:
    """节点 IP：监听地址为通配地址时探测本机实际 IP"""
    return resolve_service_ip(settings.WORKER_HOST)


def _resolve_node_name() -> str:
    """节点名称：未配置时取「主机名 + 从服务」"""
    return settings.WORKER_NAME or f"{get_hostname()} 从服务"


async def _register_worker_node() -> None:
    """登记执行器节点：首次启动采集本机信息入库，已存在则刷新版本与并发配置

    地址与端口唯一确定一个实例，同一台机器可运行多个不同端口的从服务。
    """
    from db_models import Machine

    ip = _resolve_node_ip()
    node = await Machine.filter(
        ip=ip,
        port=settings.WORKER_PORT,
        service_type=Machine.SERVICE_WORKER,
    ).first()
    if node is not None:
        node.version = settings.VERSION
        node.max_concurrency = settings.WORKER_MAX_CONCURRENCY
        await node.save()
        logger.info(
            "执行器节点已登记，刷新配置 | id=%s 地址=%s 名称=%s 并发=%s 版本=%s",
            node.id, node.endpoint, node.name, node.max_concurrency, node.version,
        )
        return None

    node = Machine(
        name=_resolve_node_name(),
        service_type=Machine.SERVICE_WORKER,
        ip=ip,
        port=settings.WORKER_PORT,
        version=settings.VERSION,
        max_concurrency=settings.WORKER_MAX_CONCURRENCY,
        **collect_system_info(),
    )
    await node.save()
    logger.info(
        "执行器节点登记完成 | id=%s 地址=%s 名称=%s 系统=%s CPU=%s核 内存=%sMB 磁盘=%sMB 并发=%s",
        node.id, node.endpoint, node.name, node.os_name,
        node.cpu_cores, node.memory_total, node.disk_total, node.max_concurrency,
    )
    return node


async def startup() -> None:
    """启动初始化：建立 Redis 连接、登记执行器节点、启动定时器

    先登记节点再启动定时器，确保首次心跳上报时节点已在库中，
    主服务读取节点列表时不会出现「有心跳键但无节点记录」的空档。
    Redis 仅用于性能采样，连不上不阻断启动，定时任务内的写入会自行跳过。
    """
    global _SERVICE_STARTED_AT
    _SERVICE_STARTED_AT = utc_now()
    await init_redis()
    await _register_worker_node()
    start_scheduler()


async def shutdown() -> None:
    """关闭清理：依次停止定时器、关闭 HTTP 客户端与 Redis 连接，数据库连接由 Tortoise 自行关闭"""
    await shutdown_scheduler()
    await close_client()
    await close_redis()


@asynccontextmanager
async def lifespan(app):
    """FastAPI 生命周期：启动登记并启动定时器 -> 提供服务 -> 停止定时器并清理"""
    await startup()
    yield
    await shutdown()