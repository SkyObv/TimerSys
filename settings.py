import os

DIR_PATH = os.path.dirname(__file__)

# 前端资源目录（模板与静态文件统一放在 master 下，供所有模块共用）
TEMPLATE_DIR = os.path.join(DIR_PATH, "master", "templates")                   # Jinja2 模板根目录
STATIC_DIR = os.path.join(DIR_PATH, "master", "static")                        # CSS / JS 等静态资源目录
STATIC_URL = "/static"                                                         # 静态资源访问前缀

# 令牌签名密钥（生产环境务必通过环境变量 TIMERSYS_SECRET_KEY 覆盖）
SECRET_KEY = os.environ.get("TIMERSYS_SECRET_KEY", "dev-only-secret-change-me")

# 认证配置
TOKEN_TYPE = "bearer"                                                          # 令牌类型
TOKEN_EXPIRE_SECONDS = int(os.environ.get("TIMERSYS_TOKEN_EXPIRE_SECONDS", 8 * 60 * 60))   # 令牌有效期，默认 8 小时
AUTH_PREFIX = "Bearer "                                                        # 请求头鉴权前缀

# 默认超级管理员（仅当用户表为空时自动创建，生产环境务必通过环境变量覆盖）
DEFAULT_ADMIN_USERNAME = os.environ.get("TIMERSYS_ADMIN_USERNAME", "admin")
DEFAULT_ADMIN_PASSWORD = os.environ.get("TIMERSYS_ADMIN_PASSWORD", "admin123456")
DEFAULT_ADMIN_NICKNAME = os.environ.get("TIMERSYS_ADMIN_NICKNAME", "超级管理员")

# 数据库配置
TORTOISE_ORM = {
    "connections": {
        "default": {
            "engine": "tortoise.backends.mysql",
            # 数据库连接凭据
            "credentials": {
                "host": "192.168.10.10",                                       # 数据库主机地址
                "port": 3306,                                                  # 数据库端口
                "user": "root",                                                # 数据库用户名
                "password": "root",                                            # 数据库密码
                "database": "timer_db",                                        # 数据库名
                "charset": "utf8mb4",                                          # 字符集
            },
            "minsize": 5,                                                      # 连接池最小连接数（默认 1)
            "maxsize": 20,                                                     # 连接池最大连接数（默认 5）建议设为 CPU核心数 × 2 + 磁盘数
        }
    },

    "apps": {
        "master": {
            "models": [                                                        # 模型路径
                "master.apps.login.models",
            ],
            "default_connection": "default",                                   # 默认连接
            "migrations": "master.apps.migrations",                            # 迁移文件位置
        }
    },
    "timezone": "Asia/Shanghai",                                               # 时区设置
}