from server.initialize import scheduler_machine
from apscheduler.triggers.interval import IntervalTrigger
import logging
from server import settings
from apps.dispatch_main.models import Machine
import aiohttp
from datetime import datetime, timezone
from run import celery_app

logger = logging.getLogger("uvicorn.error")                                    # 获取uvicorn的服务器日志

@scheduler_machine.scheduled_job(IntervalTrigger(seconds=20), id="heartbeat_1")
async def heart_request():
    """上报心跳"""
    ip = settings.MACHINE_CONFING.get("ip")
    port = settings.MACHINE_CONFING.get("port")
    ip_main = settings.DISPATCH_CONFING.get("ip")
    port_main = settings.DISPATCH_CONFING.get("port")
    machine = await Machine.get(ip=ip, port=port)
    dispatch = await Machine.get_or_none(ip=ip_main, port=port_main,type="0")
    if not dispatch:
        logger.error("主服务器配置错误，请检查！")
        raise "错误"

    # 上报心跳
    async with aiohttp.ClientSession() as session:
        async with session.post(
            url=f"{settings.HTTP_HEADER}://{ip_main}:{port_main}/dispatch/heart",
            json={
                "ip" : ip,
                "port" : port,
            }
        ) as resp:
            data = await resp.json()
            logger.info(f"响应数据:{data}")
    machine.heart_time = datetime.now(timezone.utc)
    await machine.save()
    logger.info(f"{machine.name}||{machine.ip}||{machine.port}:{machine.heart_time.astimezone()}上报心跳")
    # 转为本地时间

@celery_app.task(name="dynamic_run_task")
def dynamic_run_task():
    """动态运行模块任务"""
    pass