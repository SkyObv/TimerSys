"""从服务机器任务：周期采集本机性能并按机器码写入 Redis 历史序列

从服务采集的整机指标与主服务完全一致（CPU、内存、磁盘、开机时长都取自操作系统），
因此按机器码归组存储，同机多实例共用一个历史键，跨机器各自独立。
写入前抢占采样周期的写入权，同一台机器上即使同时运行主服务与多个从服务，
每个周期也只有一条记录落库。
"""
import logging

from apscheduler.triggers.interval import IntervalTrigger

import settings
from .scheduler import scheduler_worker
from utils import collect_runtime_info, get_machine_code, save_runtime_sample

logger = logging.getLogger(__name__)


@scheduler_worker.scheduled_job(
    IntervalTrigger(seconds=settings.RUNTIME_SAMPLE_INTERVAL_SECONDS),
    id="sample_machine_runtime",
    max_instances=1,                                                           # 上一次未结束时跳过本轮，避免任务堆叠
    coalesce=True,                                                             # 错过多次触发时合并为一次，不做补偿执行
)
async def sample_machine_runtime() -> None:
    """采集本机性能指标并按机器码追加到 Redis 历史序列

    与心跳上报互不依赖：心跳只把当前值推给主服务用于判活与列表展示，
    这里写入的是历史序列，供趋势查询使用。
    """
    metrics = collect_runtime_info()
    await save_runtime_sample(get_machine_code(), metrics)