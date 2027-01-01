from datetime import timedelta

from fastapi import HTTPException

import settings
from db_models import Machine
from master.lifespan import get_service_started_at
from permissions import current_user, generate_machine_key, machine_key_required
from utils import (
    count_runtime_samples,
    get_hostname,
    get_machine_code,
    get_os_name,
    get_uptime_seconds,
    heartbeat_key,
    load_latest_runtime_sample,
    load_master_node,
    load_runtime_history,
    load_worker_heartbeats,
    load_worker_nodes,
    resolve_service_ip,
    save_worker_heartbeat,
    seconds_since,
    utc_now,
)


_EMPTY_RUNTIME = {                                                             # 定时采集未运行时机器性能的占位值，前端据此显示「-」
    "collected_at": None,
    "cpu_usage": None,
    "cpu_cores": 0,
    "memory_total": 0,
    "memory_used": 0,
    "disk_total": 0,
    "disk_used": 0,
    "uptime_seconds": 0,
}


async def get_machine_master_view(request):
    """主服务信息：本机即主服务所在机器，服务运行数据与机器实时性能一并返回

    性能数据取定时器进程每 10 秒写入 Redis 的最新一条采样，接口进程只读不算，
    因此这里的 CPU 使用率反映的是真实采样窗口，而不是单次调用的瞬时值。
    采样按机器码归组存储，本机即主服务所在机器，读的是本机机器码对应的那一条序列。
    节点信息首次查库后缓存到 Redis，此后轮询只读 Redis，全程 0 次数据库查询。
    """
    await machine_key_required(request)
    ip = resolve_service_ip(settings.MASTER_HOST)
    node = await load_master_node()
    started = get_service_started_at()
    uptime = get_uptime_seconds()
    machine_code = node.machine_code if node is not None and node.machine_code else get_machine_code()
    sample = await load_latest_runtime_sample(machine_code) or _EMPTY_RUNTIME
    return {
        "state": Machine.STATUS_ONLINE,                                        # 能响应本接口即说明主服务进程存活
        "address": node.endpoint if node is not None else f"{ip}:{settings.MASTER_PORT}",
        "service_uptime_seconds": int(seconds_since(started) or 0),
        "started_at": started,
        "version": node.version if node is not None and node.version else settings.VERSION,
        "hostname": get_hostname(),
        "platform": get_os_name(),
        "system_uptime_seconds": uptime,
        "boot_at": utc_now() - timedelta(seconds=uptime),
        "collected_at": sample["collected_at"],
        "cpu_usage": sample["cpu_usage"],
        "memory_total": sample["memory_total"],
        "memory_used": sample["memory_used"],
        "disk_total": sample["disk_total"],
        "disk_used": sample["disk_used"],
        "samples": await count_runtime_samples(machine_code),                  # 历史采样条数，前端据此提示覆盖范围
        "history_seconds": settings.RUNTIME_HISTORY_SECONDS,
    }


async def get_machine_executors_view(request):
    """执行器节点列表：节点信息来自数据库缓存，在线状态与运行指标来自 Redis 心跳

    鉴权只校验机器密钥，不查用户表，供前端定时轮询。
    """
    await machine_key_required(request)
    nodes = await load_worker_nodes()
    heartbeats = await load_worker_heartbeats(nodes)
    executors: list[dict] = []
    online = 0
    for node in nodes:
        beat = heartbeats.get(heartbeat_key(node.ip, node.port))
        if beat is not None:
            online += 1
            node.running_tasks = int(beat.get("running_tasks", node.running_tasks or 0))
            node.max_concurrency = int(beat.get("max_concurrency") or node.max_concurrency)
        executors.append({
            "id": node.id,
            "name": node.name,
            "address": node.endpoint,
            "machine_code": node.machine_code,                                 # 同机多实例共用，前端按它把实例归到同一台机器
            "state": node.status(beat is not None),
            "running_tasks": node.running_tasks,
            "max_concurrency": node.max_concurrency,
            "weight": node.weight,
            "is_active": node.is_active,
            "version": node.version,
            "os_name": node.os_name,
            "cpu_cores": node.cpu_cores,
            "memory_total": node.memory_total,
            "disk_total": node.disk_total,
            "heartbeat": beat.get("received_at") if beat else None,
            "cpu_usage": beat.get("cpu_usage") if beat else None,
            "memory_used": beat.get("memory_used") if beat else None,
            "disk_used": beat.get("disk_used") if beat else None,
            "uptime_seconds": beat.get("uptime_seconds") if beat else None,
        })
    return {
        "executors": executors,
        "count": len(executors),
        "online": online,
        "timeout_seconds": settings.HEARTBEAT_TIMEOUT_SECONDS,
    }


async def post_machine_heartbeat_view(request, payload):
    """接收从服务心跳：凭机器密钥访问，写入 Redis 并按心跳超时自动过期

    接收时刻以主服务时钟为准，不信任上报方时间；过期由 Redis 服务端负责，
    因此从服务进程异常退出后无需任何清理，键到期即判定离线。
    """
    await machine_key_required(request)
    data = payload.model_dump()
    data["received_at"] = utc_now().isoformat()
    if not await save_worker_heartbeat(payload.ip, payload.port, data):
        raise HTTPException(status_code=503, detail="心跳写入失败，请稍后重试")
    return {
        "received_at": data["received_at"],
        "timeout_seconds": settings.HEARTBEAT_TIMEOUT_SECONDS,
    }


async def get_machine_runtime_history_view(request, limit: int | None = None, machine_code: str | None = None):
    """机器性能历史：凭机器密钥访问，按需读取最近若干条采样

    不传机器码则查本机；传入机器码可查其他机器的历史，
    同一台机器上的多个实例共用一个机器码，因此取回的是整机指标的一份序列。
    """
    await machine_key_required(request)
    code = machine_code or get_machine_code()
    samples = await load_runtime_history(code, limit)
    return {
        "machine_code": code,
        "samples": samples,
        "count": len(samples),
        "history_seconds": settings.RUNTIME_HISTORY_SECONDS,
    }


async def get_machine_key_view(request):
    """下发机器密钥：全模块唯一的登录鉴权接口，页面打开时取一次

    密钥由 SECRET_KEY 派生，浏览器算不出来，只能由服务端下发；
    下发后前端轮询全部改用密钥，不再携带令牌，也就不会查用户表。
    """
    await current_user(request)
    return {"key": generate_machine_key(), "header": settings.MACHINE_KEY_HEADER}