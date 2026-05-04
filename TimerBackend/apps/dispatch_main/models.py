from tortoise.models import Model
from tortoise import fields

class Machine(Model):
    """运行机器模型"""
    id = fields.IntField(pk=True)
    name = fields.CharField(max_length=50, description="名称")
    ip = fields.CharField(max_length=100, description="机器ip地址")
    port = fields.IntField(description="监听端口")
    status = fields.CharField(
        choices=[
            ("0","在线"),
            ("1","离线"),
        ],
        max_length=10,
        default="0",
    )
    type = fields.CharField(
        choices=[
            ("0","主"),
            ("1","从")
        ],
        max_length=10,
        default="1"
    )
    create_time = fields.DatetimeField(auto_now_add=True,description="执行器创建时间")
    online_time = fields.DatetimeField(auto_now=True,null=True,description="上次在线时间")
    heart_time = fields.DatetimeField(null=True,description="执行器上报心跳时间")
    class Meta:
        db_table = "machine"
        unique_together = ("ip", "port")
