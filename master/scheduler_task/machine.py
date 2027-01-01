"""机器相关定时任务：周期采集本机性能并按机器码追加到 Redis 历史序列"""
import logging

from apscheduler.triggers.interval import IntervalTrigger

import settings
from .scheduler import scheduler_machine
from utils import collect_runtime_info, get_machine_code, save_runtime_sample

logger = logging.getLogger(__name__)


@scheduler_machine.scheduled_job(
    IntervalTrigger(seconds=settings.RUNTIME_SAMPLE_INTERVAL_SECONDS),
    id="sample_machine_runtime",
    max_instances=1,                                                           # 上一次未结束时跳过本轮，避免任务堆叠
    coalesce=True,                                                             # 错过多次触发时合并为一次，不做补偿执行
)
async def sample_machine_runtime() -> None:
    """采集本机性能指标并按机器码追加到 Redis 历史序列

    性能数据按机器码归组：同机多实例共用一个历史键，跨机器各自独立。
    写入前会抢占采样周期的写入权，因此同一台机器上主服务与多个从服务同时采样时，
    每个周期也只有一条记录落库，不会重复占用历史容量。
    每条记录都带采集时间，按 settings.RUNTIME_HISTORY_SECONDS 保留后自动裁剪删除；
    采样节奏只由这里的间隔决定，与前端何时轮询无关。
    """
    metrics = collect_runtime_info()
    await save_runtime_sample(get_machine_code(), metrics)