"""从服务定时器：模块级单例，任务在本包内通过装饰器注册

定时器由 Web 进程的 lifespan 在启动时拉起，与接口共用同一个事件循环，
因此定时任务内不得有阻塞操作，否则会卡住接口响应。
从服务固定单进程部署，不存在多个进程重复调度的问题，也无需分布式锁。
"""
import asyncio
import logging
from datetime import timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler

logger = logging.getLogger(__name__)

scheduler_worker = AsyncIOScheduler(timezone=timezone.utc)                     # 模块级单例，导入时创建，启动时才开始调度


def start_scheduler() -> AsyncIOScheduler:
    """启动定时器：开始调度，重复调用只生效一次

    任务通过在任务模块里使用 @scheduler_worker.scheduled_job 装饰器注册，
    任务模块需在本包 __init__ 中导入，确保导入时即完成注册。
    """
    if scheduler_worker.running:
        return scheduler_worker
    scheduler_worker.start()
    logger.info("从服务定时器已启动 | 任务=%s", [job.id for job in scheduler_worker.get_jobs()])
    return scheduler_worker


async def shutdown_scheduler() -> None:
    """关闭定时器：停止调度，等待在途任务收尾"""
    if not scheduler_worker.running:
        return None
    scheduler_worker.shutdown(wait=False)
    # APScheduler 3.11 的关闭回调经 call_soon_threadsafe 排队到事件循环，让出一轮才能生效
    for _ in range(3):
        if not scheduler_worker.running:
            break
        await asyncio.sleep(0)
    logger.info("从服务定时器已关闭")
    return None