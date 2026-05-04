from contextlib import asynccontextmanager
from fastapi import FastAPI
from apps.dispatch_main.models import Machine
from server import settings
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import logging

logger = logging.getLogger("uvicorn.error")                                    # 获取uvicorn的服务器日志
scheduler_dispatch = AsyncIOScheduler()                                        # 创建调度器
scheduler_machine = AsyncIOScheduler()

@asynccontextmanager
async def dispatch_lifespan(app : FastAPI):
    """主服务启动初始化"""
    # 初始化本机配置信息
    machine, created = await Machine.update_or_create(
        ip=settings.DISPATCH_CONFING["ip"],
        port=settings.DISPATCH_CONFING["port"],
        defaults={
            "name": f"主服务_{settings.DISPATCH_CONFING['ip']}",
            "type": settings.DISPATCH_CONFING["type"],
            "status": "0",
        },
    )
    if created:
        logger.info(f"本机信息已注册: {machine.ip}:{machine.port}")
    else:
        logger.info(f"本机信息已更新: {machine.ip}:{machine.port}")
    # 启动检查心跳服务
    import apps.dispatch_main.task
    scheduler_dispatch.start()
    logger.info('定时任务以启动！')
    yield
    # 跟新本机状态
    machine.status = "1"
    await machine.save()
    logger.info(f"服务已关闭，状态已更新: {machine.ip}:{machine.port}")
    scheduler_dispatch.shutdown()
    logger.info('定时任务以关闭！')

@asynccontextmanager
async def machine_lifespan(app : FastAPI):
    """从服务启动初始化"""
    # 初始化本机配置信息
    machine, created = await Machine.update_or_create(
        ip=settings.MACHINE_CONFING["ip"],
        port=settings.MACHINE_CONFING["port"],
        defaults={
            "name": f"从服务_{settings.MACHINE_CONFING['ip']}",
            "type": settings.MACHINE_CONFING["type"],
            "status": "0",
        },
    )
    if created:
        logger.info(f"本机信息已注册: {machine.ip}:{machine.port}")
    else:
        logger.info(f"本机信息已更新: {machine.ip}:{machine.port}")
    # 启动上报心跳服务
    import apps.machines.task
    scheduler_machine.start()
    logger.info('定时任务以启动！')
    yield
    # 跟新本机状态
    machine.status = "1"
    await machine.save()
    logger.info(f"服务已关闭，状态已更新: {machine.ip}:{machine.port}")
    scheduler_machine.shutdown()
    logger.info('定时任务以关闭！')