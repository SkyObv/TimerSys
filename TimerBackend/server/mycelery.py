from celery import Celery
from server.settings import CELERY_CONFING,TORTOISE_ORM
from tortoise import Tortoise
from celery.signals import worker_ready, worker_shutdown
from asgiref.sync import async_to_sync

def create_app():
    app = Celery("Timer")
    app.conf.update(CELERY_CONFING)                                            # 加载配置文件
    app.autodiscover_tasks([
        "apps.machines.task",                                                  # 注册任务
    ])
    return app


# 初始化数据库连接
@worker_ready.connect
def init_db(**kwargs):
    async_to_sync(Tortoise.init)(config=TORTOISE_ORM)
    print("数据库初始化成功！")

@worker_shutdown.connect
def close_db(**kwargs):
    async_to_sync(Tortoise.close_connections)()
    print("已关闭数据库连接")