from server.initialize import scheduler_dispatch
from apscheduler.triggers.interval import IntervalTrigger
import logging
from apps.dispatch_main.models import Machine
from datetime import datetime, timedelta, timezone
from run import celery_app


logger = logging.getLogger("uvicorn.error")                                    # 获取uvicorn的服务器日志

@scheduler_dispatch.scheduled_job(IntervalTrigger(seconds=60), id="heartbeat")
async def heart_chack():
    """心跳检查"""
    logger.info("开始检查心跳")
    now = datetime.now(timezone.utc)
    count = await Machine.filter(
        status=0,
        type=1,
        heart_time__lt=now - timedelta(seconds=30)
    ).update(status="1")
    logger.warning(f"{count} 台机器已标记离线")

@scheduler_dispatch.scheduled_job(IntervalTrigger(seconds=90), id="heartbeat")
async def task_beat_chack():
    """生产者"""
    pass