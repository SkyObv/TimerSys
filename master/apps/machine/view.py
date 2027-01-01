from datetime import timedelta

import settings
from db_models import Machine
from master.lifespan import get_service_started_at
from permissions import current_user, generate_machine_key, machine_key_required
from utils import (
    count_runtime_samples,
    get_hostname,
    get_os_name,
    get_uptime_seconds,
    load_latest_runtime_sample,
    load_runtime_history,
    resolve_service_ip,
    seconds_since,
    utc_now,
)


def _current_server_info() -> dict:
    """当前服务器信息：能响应本接口即说明本机在线，运行时长取系统开机时长"""
    uptime = get_uptime_seconds()
    return {
        "state": Machine.STATUS_ONLINE,
        "hostname": get_hostname(),
        "platform": get_os_name(),
        "uptime_seconds": uptime,
        "boot_at": utc_now() - timedelta(seconds=uptime),
    }


async def _master_server_info() -> dict:
    """主服务信息：优先取登记记录，未登记时回退配置值"""
    ip = resolve_service_ip(settings.MASTER_HOST)
    node = await Machine.filter(
        ip=ip,
        port=settings.MASTER_PORT,
        service_type=Machine.SERVICE_MASTER,
    ).first()
    started = get_service_started_at()
    return {
        "state": node.status if node is not None else Machine.STATUS_ONLINE,
        "address": node.endpoint if node is not None else f"{ip}:{settings.MASTER_PORT}",
        "uptime_seconds": int(seconds_since(started) or 0),
        "started_at": started,
        "version": node.version if node is not None and node.version else settings.VERSION,
        "heartbeat": node.last_heartbeat if node is not None else None,             # 主服务不参与心跳，恒为 None
    }


async def _executor_list() -> list[dict]:
    """执行器节点列表，状态由心跳与并发数实时推算"""
    nodes = await Machine.filter(service_type=Machine.SERVICE_WORKER)
    return [
        {
            "id": node.id,
            "name": node.name,
            "address": node.endpoint,
            "state": node.status,
            "running_tasks": node.running_tasks,
            "max_concurrency": node.max_concurrency,
            "heartbeat": node.last_heartbeat,
        }
        for node in nodes
    ]


async def get_machine_overview_view(request):
    """服务器管理页概览：当前服务器、主服务与执行器节点列表"""
    await current_user(request)
    return {
        "current_server": _current_server_info(),
        "master": await _master_server_info(),
        "executors": await _executor_list(),
    }


_EMPTY_RUNTIME = {
    "collected_at": None,
    "cpu_usage": None,
    "cpu_cores": 0,
    "memory_total": 0,
    "memory_used": 0,
    "disk_total": 0,
    "disk_used": 0,
    "uptime_seconds": 0,
}


async def get_machine_runtime_view(request):
    """本机最新性能指标：凭机器密钥访问，读定时器进程写入的 Redis 历史，不查用户表"""
    await machine_key_required(request)
    latest = await load_latest_runtime_sample()
    return {
        **(latest or _EMPTY_RUNTIME),                                          # 定时器进程未运行时返回空值
        "samples": await count_runtime_samples(),                               # 历史序列条数，供前端提示覆盖范围
        "history_seconds": settings.RUNTIME_HISTORY_SECONDS,
    }


async def get_machine_runtime_history_view(request, limit: int | None = None):
    """本机性能历史：凭机器密钥访问，按需读取最近若干条采样"""
    await machine_key_required(request)
    samples = await load_runtime_history(limit)
    return {
        "samples": samples,
        "count": len(samples),
        "history_seconds": settings.RUNTIME_HISTORY_SECONDS,
    }


async def get_machine_key_view(request):
    """下发机器密钥：需登录，页面打开时取一次，后续轮询不再查库"""
    await current_user(request)
    return {"key": generate_machine_key(), "header": settings.MACHINE_KEY_HEADER}