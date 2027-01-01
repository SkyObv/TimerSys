from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class MasterServerSerializes(BaseModel):
    """主服务信息：本机即主服务所在机器，服务运行数据与机器实时性能一并返回"""
    state: str
    address: str
    service_uptime_seconds: int                                                # 服务进程运行时长
    started_at: Optional[datetime]
    version: str
    hostname: str
    platform: str
    system_uptime_seconds: int                                                 # 系统开机时长
    boot_at: Optional[datetime]
    collected_at: Optional[datetime]                                           # 性能采样时刻，为空表示定时采集未运行
    cpu_usage: Optional[float]                                                 # CPU 使用率百分比，首次采样时为空
    memory_total: int                                                          # 内存总量（MB）
    memory_used: int                                                           # 内存已用量（MB）
    disk_total: int                                                            # 磁盘总量（MB）
    disk_used: int                                                             # 磁盘已用量（MB）
    samples: int                                                               # 历史采样条数
    history_seconds: int                                                       # 历史保留时长（秒）


class ExecutorServerSerializes(BaseModel):
    """执行器节点信息：注册信息来自数据库，在线状态与运行指标来自 Redis 心跳"""
    id: int
    name: str
    address: str
    machine_code: Optional[str]                                              # 机器码，同一台机器上的多个实例共用一个值，页面据此归组
    state: str
    running_tasks: int
    max_concurrency: int
    weight: int
    is_active: bool
    version: Optional[str]
    os_name: Optional[str]
    cpu_cores: int
    memory_total: int
    disk_total: int
    heartbeat: Optional[datetime]                                              # 最后心跳时刻，为空表示已离线
    cpu_usage: Optional[float]
    memory_used: Optional[int]
    disk_used: Optional[int]
    uptime_seconds: Optional[int]


class ExecutorListSerializes(BaseModel):
    """执行器节点列表"""
    executors: list[ExecutorServerSerializes]
    count: int                                                                 # 注册节点总数
    online: int                                                                # 有心跳的节点数
    timeout_seconds: int                                                       # 心跳超时秒数，前端可据此提示


class WorkerHeartbeatSerializes(BaseModel):
    """从服务心跳上报内容：本机静态信息 + 实时运行指标"""
    ip: str
    port: int
    name: str
    version: str
    max_concurrency: int
    running_tasks: int
    os_name: str
    cpu_cores: int
    memory_total: int
    disk_total: int
    cpu_usage: Optional[float]
    memory_used: int
    disk_used: int
    uptime_seconds: int


class HeartbeatAckSerializes(BaseModel):
    """心跳接收结果"""
    received_at: datetime                                                      # 主服务收到的时刻，以主服务时钟为准
    timeout_seconds: int                                                       # 心跳键过期秒数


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


class RuntimeHistorySerializes(BaseModel):
    """机器性能历史：按时间从旧到新的采样序列"""
    machine_code: str                                                          # 机器码，同一台机器的多个实例共用一个值
    samples: list[RuntimeInfoSerializes]                                       # 采样序列
    count: int                                                                 # 本次返回的条数
    history_seconds: int                                                       # 历史保留时长（秒）


class MachineKeySerializes(BaseModel):
    """机器密钥（页面打开时下发一次，此后轮询全部凭它访问，不再携带令牌）"""
    key: str                                                                   # 密钥值，请求时放入 X-Machine-Key 请求头
    header: str                                                                # 应携带的请求头名称