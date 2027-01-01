from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class CurrentServerSerializes(BaseModel):
    """当前服务器信息（本机硬件与系统）"""
    state: str
    hostname: str
    platform: str
    uptime_seconds: int
    boot_at: Optional[datetime]


class MasterServerSerializes(BaseModel):
    """主服务信息"""
    state: str
    address: str
    uptime_seconds: int
    started_at: Optional[datetime]
    version: str
    heartbeat: Optional[datetime]


class ExecutorServerSerializes(BaseModel):
    """执行器节点信息"""
    id: int
    name: str
    address: str
    state: str
    running_tasks: int
    max_concurrency: int
    heartbeat: Optional[datetime]


class MachineOverviewSerializes(BaseModel):
    """服务器管理页概览"""
    current_server: CurrentServerSerializes
    master: MasterServerSerializes
    executors: list[ExecutorServerSerializes]


class RuntimeInfoSerializes(BaseModel):
    """本机性能单条采样（由定时器进程采集后追加到 Redis，接口直接读取）"""
    collected_at: Optional[datetime]                                            # 采集时间，为空表示定时器进程未运行
    cpu_usage: Optional[float]                                                 # CPU 使用率百分比，首次采样时为空
    cpu_cores: int                                                             # CPU 逻辑核心数
    memory_total: int                                                          # 内存总量（MB）
    memory_used: int                                                           # 内存已用量（MB）
    disk_total: int                                                            # 磁盘总量（MB）
    disk_used: int                                                             # 磁盘已用量（MB）
    uptime_seconds: int                                                        # 系统运行秒数


class RuntimeLatestSerializes(RuntimeInfoSerializes):
    """本机最新性能指标：单条采样数据 + 历史覆盖范围"""
    samples: int                                                               # 历史序列中的采样条数
    history_seconds: int                                                       # 历史保留时长（秒）


class RuntimeHistorySerializes(BaseModel):
    """本机性能历史：按时间从旧到新的采样序列"""
    samples: list[RuntimeInfoSerializes]                                       # 采样序列
    count: int                                                                 # 本次返回的条数
    history_seconds: int                                                       # 历史保留时长（秒）


class MachineKeySerializes(BaseModel):
    """机器密钥（页面打开时下发一次，供高频采集接口免登录使用）"""
    key: str                                                                   # 密钥值，请求时放入 X-Machine-Key 请求头
    header: str                                                                # 应携带的请求头名称