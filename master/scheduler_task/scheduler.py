"""主服务定时器：模块级单例，任务在本包内通过装饰器注册

定时器只在独立进程 master.scheduler_runner 中启动，Web 进程不启动它，
因此不存在多个进程重复调度的问题，也无需分布式锁。
"""
import asyncio
import importlib
import logging
from datetime import timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler

logger = logging.getLogger(__name__)

scheduler_machine = AsyncIOScheduler(timezone=timezone.utc)                    # 模块级单例，导入时创建，启动时才开始调度


def start_scheduler() -> AsyncIOScheduler:
    """启动定时器：注册任务并开始调度，重复调用只生效一次"""
    if scheduler_machine.running:
        return scheduler_machine
    from . import machine                                                      # 延迟导入，触发装饰器注册，同时避免与本包循环导入
    if not scheduler_machine.get_jobs():
        # 关闭定时器会清空任务存储，而模块已被缓存不会重跑装饰器，此时重新执行任务模块补注册
        importlib.reload(machine)
    scheduler_machine.start()
    logger.info("定时器已启动 | 任务=%s", [job.id for job in scheduler_machine.get_jobs()])
    return scheduler_machine


async def shutdown_scheduler() -> None:
    """关闭定时器：停止调度，等待在途任务收尾"""
    if not scheduler_machine.running:
        return None
    scheduler_machine.shutdown(wait=False)
    # APScheduler 3.11 的关闭回调经 call_soon_threadsafe 排队到事件循环，让出一轮才能生效
    for _ in range(3):
        if not scheduler_machine.running:
            break
        await asyncio.sleep(0)
    logger.info("定时器已关闭")
    return None