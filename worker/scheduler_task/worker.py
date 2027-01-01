"""从服务心跳任务：定时向主服务上报本机信息与运行状态，主服务写入 Redis 并按超时自动过期"""
import logging

import httpx
from apscheduler.triggers.interval import IntervalTrigger

import settings
from db_models import Machine
from permissions import generate_machine_key
from utils import (
    collect_runtime_info,
    get_hostname,
    get_os_name,
    resolve_service_ip,
)
from .scheduler import scheduler_worker

logger = logging.getLogger(__name__)

_client: httpx.AsyncClient | None = None                                       # 全局 HTTP 客户端，复用连接池
_report_failed = False                                                         # 连续上报失败只记一次日志，恢复后再重新告警


def get_client() -> httpx.AsyncClient:
    """获取全局 HTTP 客户端，首次调用时创建"""
    global _client
    if _client is None:
        _client = httpx.AsyncClient(timeout=httpx.Timeout(5.0, connect=3.0))
    return _client


async def close_client() -> None:
    """关闭 HTTP 客户端，释放连接池"""
    global _client
    if _client is None:
        return None
    await _client.aclose()
    _client = None
    return None


async def resolve_master_base_url() -> str | None:
    """主服务访问地址：从节点表读取已登记的主服务记录，未登记时返回 None"""
    master = await Machine.filter(service_type=Machine.SERVICE_MASTER).first()
    if master is None or not master.ip:
        return None
    host = f"[{master.ip}]" if ":" in master.ip else master.ip                      # IPv6 地址需加方括号才能拼成 URL
    return f"http://{host}:{master.port}"


def build_heartbeat_payload() -> dict:
    """组装心跳内容：本机静态信息 + 实时性能指标"""
    metrics = collect_runtime_info()
    return {
        "ip": resolve_service_ip(settings.WORKER_HOST),
        "port": settings.WORKER_PORT,
        "name": settings.WORKER_NAME or f"{get_hostname()} 从服务",
        "version": settings.VERSION,
        "max_concurrency": settings.WORKER_MAX_CONCURRENCY,
        "running_tasks": 0,                                                    # 任务调度尚未接入，运行中任务数恒为 0
        "os_name": get_os_name(),
        **metrics,
    }


@scheduler_worker.scheduled_job(
    IntervalTrigger(seconds=settings.WORKER_HEARTBEAT_SECONDS),
    id="report_worker_heartbeat",
    max_instances=1,                                                           # 上一次未结束时跳过本轮，避免任务堆叠
    coalesce=True,                                                             # 错过多次触发时合并为一次，不做补偿执行
)
async def report_worker_heartbeat() -> None:
    """上报一次心跳：主服务据此写入 Redis 并续期，键到期即判定本节点离线"""
    global _report_failed
    base_url = await resolve_master_base_url()
    if base_url is None:
        logger.warning("主服务节点未登记，跳过本次心跳上报")
        return None

    headers = {settings.MACHINE_KEY_HEADER: generate_machine_key()}
    try:
        response = await get_client().post(
            f"{base_url}/machine/heartbeat",
            json=build_heartbeat_payload(),
            headers=headers,
        )
        response.raise_for_status()
    except Exception as exc:                                                   # noqa: BLE001
        if not _report_failed:
            logger.warning("心跳上报失败 | 主服务=%s 错误=%s", base_url, exc)
            _report_failed = True
        return None
    if _report_failed:
        logger.info("心跳上报已恢复 | 主服务=%s", base_url)
        _report_failed = False
    return None