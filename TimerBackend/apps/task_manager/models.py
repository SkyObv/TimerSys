from tortoise.models import Model
from tortoise import fields

class IntervalSchedule(Model):
    """间隔时间表 """
    id = fields.IntField(pk=True)
    every = fields.IntField(description="间隔数值")
    period = fields.CharField(
        max_length=24,
        choices=[
            ("days", "天"),
            ("hours", "小时"),
            ("minutes", "分钟"),
            ("seconds", "秒"),
            ("microseconds", "微秒")
        ],
        description="间隔单位"
    )

    class Meta:
        table = "celery_interval_schedule"
        unique_together = (("every", "period"),)                                    # 确保不重复创建相同的间隔规则

    def __str__(self):
        return f"Every {self.every} {self.period}"

class CrontabSchedule(Model):
    """定时启动规则表 """
    id = fields.IntField(pk=True)
    minute = fields.CharField(max_length=60, default="*", description="分钟")
    hour = fields.CharField(max_length=24, default="*", description="小时")
    day_of_month = fields.CharField(max_length=31, default="*", description="每月的几天")
    month_of_year = fields.CharField(max_length=12, default="*", description="月份")
    day_of_week = fields.CharField(max_length=64, default="*", description="每周的几天")
    timezone = fields.CharField(max_length=64, default="UTC", description="时区")

    class Meta:
        table = "celery_crontab_schedule"

    def __str__(self):
        return f"{self.minute} {self.hour} {self.day_of_month} {self.month_of_year} {self.day_of_week} ({self.timezone})"

class TaskManager(Model):
    """任务模型"""
    id = fields.IntField(pk=True)
    name = fields.CharField(max_length=200, unique=True, description="任务名称")
    task = fields.CharField(max_length=200, description="任务执行路径(如: my_app.tasks.add)")

    # 关联调度规则 (两者只能填一个)
    interval = fields.ForeignKeyField(
        "task_manager.IntervalSchedule",
        null=True,
        on_delete=fields.CASCADE,
        description="间隔调度规则"
    )
    crontab = fields.ForeignKeyField(
        "task_manager.CrontabSchedule",
        null=True,
        on_delete=fields.CASCADE,
        description="Crontab调度规则"
    )

    # 任务参数
    kwargs = fields.JSONField(default=dict, description="关键字参数 (JSON格式)")

    # 日志追踪
    uuid = fields.UUIDField(index=True, description="单个任务日志追踪唯一标识")
    log = fields.ForeignKeyField(
        "task_manager.TaskLog",
        related_name="task_info"
    )

    # 执行状态
    enabled = fields.BooleanField(default=True, description="是否启用")
    last_run_at = fields.DatetimeField(null=True, description="上一次执行时间")
    total_run_count = fields.IntField(default=0, description="总执行次数")

    # 记录变更时间
    date_changed = fields.DatetimeField(auto_now=True, description="最后修改时间")
    description = fields.TextField(null=True, description="任务描述")

    class Meta:
        table = "celery_periodic_task"
        # 确保任务要么指定 interval，要么指定 crontab，但在数据库层面通常允许都为null，由业务逻辑校验

    def __str__(self):
        return f"<PeriodicTask: {self.name}>"

class TaskLog(Model):
    """下发单个任务日志追踪模型"""
    TASK_STATUS_CHOICES = [
        ("任务下发","任务下发"),
        ("正在执行","正在执行"),
        ("任务失败","任务失败"),
        ("任务成功","任务成功"),
        ("等待重试","等待重试"),
    ]

    id = fields.IntField(pk=True)

    # 日志关联任务
    uuid = fields.UUIDField(index=True, description="单个任务日志追踪唯一标识")
    task_foreign = fields.ForeignKeyField(
        "task_manager.TaskManager",
        related_name="task_logs",
    )

    status = fields.CharField(max_length=64, choices=TASK_STATUS_CHOICES)      # 任务状态
    retry_count = fields.IntField(description="重试次数")
    update_time = fields.DatetimeField(auto_now=True, null=True, description="任务更新时间")
    create_time = fields.DatetimeField(auto_now_add=True, description="任务创建时间")
