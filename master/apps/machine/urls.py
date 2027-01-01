from fastapi import APIRouter, Query, Request

import settings
from .serilizes import (
    ExecutorListSerializes,
    HeartbeatAckSerializes,
    MachineKeySerializes,
    MasterServerSerializes,
    RuntimeHistorySerializes,
    WorkerHeartbeatSerializes,
)
from .view import (
    get_machine_executors_view,
    get_machine_key_view,
    get_machine_master_view,
    get_machine_runtime_history_view,
    post_machine_heartbeat_view,
)

router = APIRouter(
    prefix="/machine",
    tags=["机器管理模块"],
)


@router.get(
    "/key",
    response_model=MachineKeySerializes,
    summary="获取机器密钥",
    description="本模块唯一的登录鉴权接口：页面打开时取一次密钥，此后所有机器数据接口凭密钥访问，不再携带令牌。需登录。",
)
async def get_machine_key(request: Request):
    """机器密钥"""
    return await get_machine_key_view(request=request)


@router.get(
    "/master",
    response_model=MasterServerSerializes,
    summary="获取主服务信息",
    description="本机即主服务所在机器，一次返回服务地址、进程运行时长、系统开机时长与机器实时性能（CPU / 内存 / 磁盘）。凭 X-Machine-Key 请求头访问，不查用户表，供前端定时轮询。",
)
async def get_machine_master(request: Request):
    """主服务信息"""
    return await get_machine_master_view(request=request)


@router.get(
    "/executors",
    response_model=ExecutorListSerializes,
    summary="获取执行器节点列表",
    description="节点注册信息取自数据库（命中 Redis 缓存则不查库），在线状态与运行指标取自 Redis 心跳，无心跳即判定离线。凭 X-Machine-Key 请求头访问，不查用户表，供前端定时轮询。",
)
async def get_machine_executors(request: Request):
    """执行器节点列表"""
    return await get_machine_executors_view(request=request)


@router.post(
    "/heartbeat",
    response_model=HeartbeatAckSerializes,
    summary="接收从服务心跳",
    description="从服务定时上报本机信息与运行状态，写入 Redis 并按心跳超时自动过期，不写数据库。凭 X-Machine-Key 请求头访问。",
)
async def post_machine_heartbeat(request: Request, payload: WorkerHeartbeatSerializes):
    """接收从服务心跳"""
    return await post_machine_heartbeat_view(request=request, payload=payload)


@router.get(
    "/runtime/history",
    response_model=RuntimeHistorySerializes,
    summary="获取机器性能历史",
    description="读取定时器进程写入 Redis 的性能历史序列（默认保留 5 小时，到期自动删除），按时间从旧到新返回。性能数据按机器码归组，不传机器码则查本机，传机器码可查其他机器。凭 X-Machine-Key 请求头访问。",
)
async def get_machine_runtime_history(
    request: Request,
    limit: int | None = Query(
        default=None,
        ge=1,
        le=settings.RUNTIME_HISTORY_MAX,
        description="只取最近若干条，不传则返回全部历史",
    ),
    machine_code: str | None = Query(
        default=None,
        description="机器码，不传则查本机；同一台机器的多个实例共用一个机器码",
    ),
):
    """机器性能历史"""
    return await get_machine_runtime_history_view(request=request, limit=limit, machine_code=machine_code)