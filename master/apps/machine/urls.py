from fastapi import APIRouter, Query, Request

import settings
from .serilizes import (
    MachineKeySerializes,
    MachineOverviewSerializes,
    RuntimeHistorySerializes,
    RuntimeLatestSerializes,
)
from .view import (
    get_machine_key_view,
    get_machine_overview_view,
    get_machine_runtime_history_view,
    get_machine_runtime_view,
)

router = APIRouter(
    prefix="/machine",
    tags=["机器管理模块"],
)


@router.get(
    "/overview",
    response_model=MachineOverviewSerializes,
    summary="获取服务器概览",
    description="返回当前服务器、主服务与执行器节点的实时状态，供服务器管理页展示。需登录。",
)
async def get_machine_overview(request: Request):
    """服务器概览"""
    return await get_machine_overview_view(request=request)


@router.get(
    "/runtime",
    response_model=RuntimeLatestSerializes,
    summary="获取本机最新性能",
    description="读取定时器进程追加到 Redis 的最新一条性能采样（CPU、内存、磁盘占用与系统运行时长），并附带历史覆盖范围。凭 X-Machine-Key 请求头访问，不查用户表，供前端定时轮询。",
)
async def get_machine_runtime(request: Request):
    """本机最新性能"""
    return await get_machine_runtime_view(request=request)


@router.get(
    "/runtime/history",
    response_model=RuntimeHistorySerializes,
    summary="获取本机性能历史",
    description="读取定时器进程写入 Redis 的性能历史序列（默认保留 5 小时，到期自动删除），按时间从旧到新返回。凭 X-Machine-Key 请求头访问。",
)
async def get_machine_runtime_history(
    request: Request,
    limit: int | None = Query(
        default=None,
        ge=1,
        le=settings.RUNTIME_HISTORY_MAX,
        description="只取最近若干条，不传则返回全部历史",
    ),
):
    """本机性能历史"""
    return await get_machine_runtime_history_view(request=request, limit=limit)


@router.get(
    "/key",
    response_model=MachineKeySerializes,
    summary="获取机器密钥",
    description="下发免登录访问机器数据接口所需的密钥，页面打开时取一次即可。需登录。",
)
async def get_machine_key(request: Request):
    """机器密钥"""
    return await get_machine_key_view(request=request)