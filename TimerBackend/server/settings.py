import os
# 项目地址
DIR_PATH = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))

# 主服务配置
DISPATCH_CONFING = {
    "ip" : "127.0.0.1",
    "port" : "9010",
    "type" : "0",
    "worker" : 1                                                               # worker启动参数
}
# 从服务配置
MACHINE_CONFING = {
    "ip" : "127.0.0.1",
    "port" : "9000",
    "type" : "1",
    "worker" : 1
}

# 协议配置
HTTP_HEADER = "http"

# Tortoise ORM 配置
TORTOISE_ORM = {
    "connections": {
        "default": {                                                           # 数据库连接名称
            "engine": "tortoise.backends.mysql",
            # 数据库连接凭据
            "credentials": {
                "host": "localhost",                                           # 数据库主机地址
                "port": 3306,                                                  # 数据库端口
                "user": "root",                                                # 数据库用户名
                "password": "root",                                            # 数据库密码
                "database": "timer_db",                                        # 数据库名
                "charset": "utf8mb4",                                          # 字符集
            },
            "minsize": 1,                                                      # 连接池最小连接数（默认 1)
            "maxsize": 5,                                                      # 连接池最大连接数（默认 5）建议设为 CPU核心数 × 2 + 磁盘数
        }
    },

    "apps": {                                                                  # 模型命名空间
        "dispatch_main": {
            "models": [                                                        # 模型路径
                "apps.dispatch_main.models",
            ],
            "default_connection": "default",                                   # 默认连接
            "migrations": "apps.dispatch_main.migrations",                     # 迁移文件位置
        },
        "machines": {
            "models": [                                                        # 模型路径
                "apps.machines.models",
            ],
            "default_connection": "default",                                   # 默认连接
            "migrations": "apps.machines.migrations",                          # 迁移文件位置
        },
        "task_manager": {
            "models": [
                "apps.task_manager.models",
            ],
            "default_connection": "default",
            "migrations": "apps.task_manager.migrations",
        },
    },
    "timezone": "Asia/Shanghai",                                               # 时区设置
}

# celery 配置
CELERY_CONFING = {
    "broker_url" : "redis://localhost:6379/0",                                 # 消息队列
    "result_backend" : "redis://localhost:6379/1",                             # 结果队列

    "task_serializer" : 'json',
    "result_serializer" : 'json',
    "accept_content" : ['json'],

    "timezone" : 'Asia/Shanghai',                                              # 使用的时区

    "task_default_retry_delay" : 60,                                           # 60秒
    "task_max_retries" : 5,                                                    # 任务失败默认重试次数
    "worker_prefetch_multiplier" : 1,                                          # 一次性最大任务抓取数
    "worker_max_tasks_per_child" : 500,                                        # 最大任务数限制
}