from tortoise import fields
from tortoise.models import Model

import settings
from utils import is_expired


class Machine(Model):
    """服务节点表：一台机器可运行多个服务实例，按 ip + port 唯一标识一个实例"""
    SERVICE_MASTER = "master"                                                  # 主服务，负责任务管理与调度下发
    SERVICE_WORKER = "worker"                                                  # 子服务，负责执行任务
    STATUS_ONLINE = "online"                                                   # 在线空闲
    STATUS_BUSY = "busy"                                                       # 在线且任务已满
    STATUS_OFFLINE = "offline"                                                 # 心跳超时或从未上报

    id = fields.IntField(pk=True)
    name = fields.CharField(max_length=64, description="机器名称，页面展示用")
    service_type = fields.CharField(
        max_length=16,
        default=SERVICE_WORKER,
        db_index=True,
        choices=[(SERVICE_MASTER, "主服务"), (SERVICE_WORKER, "子服务")],
        description="服务角色：master 主服务 / worker 子服务"
    )
    ip = fields.CharField(max_length=45, description="服务地址，支持 IPv4 / IPv6")
    port = fields.IntField(description="服务监听端口，同一机器不同端口算不同实例")
    machine_code = fields.CharField(
        max_length=64,
        null=True,
        db_index=True,
        description="机器硬件指纹，用于归组同一台机器上的多个实例"
    )
    last_heartbeat = fields.DatetimeField(null=True, description="最后一次心跳时间，仅子服务上报，主服务不写")
    is_active = fields.BooleanField(default=True, description="是否参与任务调度，管理员可下线维护")
    max_concurrency = fields.IntField(default=4, description="最大并发任务数")
    running_tasks = fields.IntField(default=0, description="当前运行任务数")
    weight = fields.IntField(default=1, description="调度权重，机器性能不同时按比例分派")
    os_name = fields.CharField(max_length=64, null=True, description="操作系统名称")
    cpu_cores = fields.IntField(default=0, description="CPU 核心数")
    memory_total = fields.IntField(default=0, description="总内存（MB）")
    disk_total = fields.IntField(default=0, description="总磁盘（MB）")
    version = fields.CharField(max_length=32, null=True, description="服务版本号")
    remark = fields.CharField(max_length=255, null=True, description="备注")
    tags = fields.JSONField(null=True, description="标签列表，用于按标签分组派发任务")
    created_at = fields.DatetimeField(auto_now_add=True, description="注册时间")
    updated_at = fields.DatetimeField(auto_now=True, description="业务信息更新时间")

    class Meta:
        table = "machine_info"
        unique_together = (("ip", "port"),)                                    # 同一地址同一端口唯一，防重复注册
        ordering = ["-id"]

    def __str__(self):
        return f"{self.name}({self.endpoint})"

    @property
    def endpoint(self) -> str:
        """服务访问地址"""
        return f"{self.ip}:{self.port}"

    @property
    def is_master(self) -> bool:
        """是否主服务"""
        return self.service_type == self.SERVICE_MASTER

    @property
    def is_worker(self) -> bool:
        """是否子服务"""
        return self.service_type == self.SERVICE_WORKER

    @property
    def is_online(self) -> bool:
        """是否在线：主服务不参与心跳，能读到记录即说明进程存活；子服务按心跳超时判定"""
        if self.is_master:
            return True
        return not is_expired(self.last_heartbeat, settings.HEARTBEAT_TIMEOUT_SECONDS)

    @property
    def is_busy(self) -> bool:
        """任务是否已满"""
        return self.running_tasks >= self.max_concurrency

    @property
    def status(self) -> str:
        """运行状态，由心跳与并发数推算，不落库以免产生脏数据"""
        if not self.is_online:
            return self.STATUS_OFFLINE
        return self.STATUS_BUSY if self.is_busy else self.STATUS_ONLINE

    @property
    def can_accept_task(self) -> bool:
        """是否可接新任务：需为子服务、已启用、在线且未满载"""
        return self.is_worker and self.is_active and self.is_online and not self.is_busy