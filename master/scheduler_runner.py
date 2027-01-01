"""主服务定时器进程：独立运行，周期采集本机性能并写入 Redis

与 Web 进程分开启动，职责单一：不监听端口、不初始化 ORM，只依赖 Redis。
Web 进程通过 utils.load_runtime_history 读取这里写入的历史序列。

启动方式：python -m master.scheduler_runner
"""
import asyncio
import logging

from master.scheduler_task import shutdown_scheduler, start_scheduler
from utils import close_redis, init_redis

logger = logging.getLogger(__name__)


async def run_forever() -> None:
    """常驻运行定时器，直到进程被终止"""
    if not await init_redis():
        logger.error("Redis 不可用，定时器进程退出")
        return None
    start_scheduler()
    try:
        await asyncio.Event().wait()                                           # 永不完成，靠信号终止进程
    finally:
        await shutdown_scheduler()
        await close_redis()
        logger.info("定时器进程已退出")
    return None


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s:     %(message)s",
    )
    try:
        asyncio.run(run_forever())
    except KeyboardInterrupt:                                                  # Ctrl+C 正常退出，不打印堆栈
        pass


if __name__ == "__main__":
    main()