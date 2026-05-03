from contextlib import asynccontextmanager
from fastapi import FastAPI
from apps.dispatch_main.models import Machine
from server import settings
from apscheduler.schedulers.asyncio import AsyncIOScheduler

scheduler = AsyncIOScheduler()                                                 # 创建调度器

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
        print(f"本机信息已注册: {machine.ip}:{machine.port}")
    else:
        print(f"本机信息已更新: {machine.ip}:{machine.port}")
    # 启动检查心跳服务
    yield
    # 跟新本机状态
    machine.status = "1"
    await machine.save()
    print(f"服务已关闭，状态已更新: {machine.ip}:{machine.port}")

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
        print(f"本机信息已注册: {machine.ip}:{machine.port}")
    else:
        print(f"本机信息已更新: {machine.ip}:{machine.port}")
    # 启动上报心跳服务
    yield
    # 跟新本机状态
    machine.status = "1"
    await machine.save()
    print(f"服务已关闭，状态已更新: {machine.ip}:{machine.port}")