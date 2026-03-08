import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))                               # 项目问价根目录

# 数据库配置 mysql://用户名:密码@主机:端口/数据库名
DATABASE_URL = 'mysql://root:root@localhost:3306/TimerBackend'
TORTOISE_ORM = {
    'connections': {
        'default': DATABASE_URL                                                     # 数据库链接地址
    },
    'apps': {
        'models': {
            'models': ['models'],                                                   # 模型位置
            'default_connection': 'default',                                        # 默认连接
            'migrations': 'TimerBackend.models.migrations'                          # 迁移文件位置
        },
    },
    'use_tz': False,
    'timezone': 'Asia/Shanghai',                                                    # 时区配置
}