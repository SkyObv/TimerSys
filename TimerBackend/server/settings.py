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

# Tortoise ORM 配置
TORTOISE_ORM = {
    "connections": {
        "default": {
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

    "apps": {
        "models": {
            "models": [                                                        # 模型路径
                "apps.dispatch_main.models",
                "apps.machines.models",
            ],
            "default_connection": "default",                                   # 默认连接
            "migrations": "apps.migrations",                                   # 迁移文件位置
        }
    },
    "timezone": "Asia/Shanghai",                                               # 时区设置
}