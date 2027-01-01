"""主服务生命周期：启动初始化、提供服务、关闭清理"""
import logging
from contextlib import asynccontextmanager
from datetime import datetime

import settings
from utils import close_redis, init_redis, save_master_node, utc_now
from utils.system_info import collect_system_info, get_hostname, resolve_service_ip

logger = logging.getLogger(__name__)

_SERVICE_STARTED_AT: datetime | None = None                                    # 主服务进程启动时间，启动初始化时写入


def get_service_started_at() -> datetime | None:
    """主服务进程启动时间，未启动时返回 None"""
    return _SERVICE_STARTED_AT


def _resolve_node_ip() -> str:
    """节点 IP：监听地址为通配地址时探测本机实际 IP"""
    return resolve_service_ip(settings.MASTER_HOST)


def _resolve_node_name() -> str:
    """节点名称：未配置时取「主机名 + 主服务」"""
    return settings.MASTER_NAME or f"{get_hostname()} 主服务"


async def _ensure_master_node() -> None:
    """登记主服务节点：首次启动采集本机信息入库，已存在则跳过

    主服务即前端页面本身，不参与心跳上报，在线状态由进程存活决定。
    登记完成后把节点写入 Redis 缓存，此后轮询接口只读 Redis，不再查库。
    """
    from db_models import Machine

    ip = _resolve_node_ip()
    node = await Machine.filter(
        ip=ip,
        port=settings.MASTER_PORT,
        service_type=Machine.SERVICE_MASTER,
    ).first()
    if node is not None:
        logger.info(
            "主服务节点已登记，跳过采集 | id=%s 地址=%s 名称=%s",
            node.id, node.endpoint, node.name,
        )
        await save_master_node(node)
        return None

    node = Machine(
        name=_resolve_node_name(),
        service_type=Machine.SERVICE_MASTER,
        ip=ip,
        port=settings.MASTER_PORT,
        version=settings.VERSION,
        **collect_system_info(),
    )
    await node.save()
    logger.info(
        "主服务节点登记完成 | id=%s 地址=%s 名称=%s 系统=%s CPU=%s核 内存=%sMB 磁盘=%sMB 版本=%s",
        node.id, node.endpoint, node.name, node.os_name,
        node.cpu_cores, node.memory_total, node.disk_total, node.version,
    )
    await save_master_node(node)
    return node


async def startup() -> None:
    """启动初始化：数据库就绪后创建默认超级管理员并登记主服务节点"""
    global _SERVICE_STARTED_AT
    from master.apps.login.view import ensure_default_admin_view          # 延迟导入，避免包初始化期循环依赖
    _SERVICE_STARTED_AT = utc_now()
    await init_redis()
    await ensure_default_admin_view()
    logger.info("默认管理员检查完成")
    await _ensure_master_node()


async def shutdown() -> None:
    """关闭清理：释放 Redis 连接池，数据库连接由 Tortoise 自行关闭"""
    await close_redis()
    return None


@asynccontextmanager
async def lifespan(app):
    """FastAPI 生命周期：启动初始化 -> 提供服务 -> 关闭清理

    定时器不在这里启动，它跑在独立进程 master.scheduler_runner 中，
    Web 进程只通过 Redis 读取它采集的性能快照。
    """
    await startup()
    yield
    await shutdown()