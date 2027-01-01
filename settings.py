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

# 主服务配置（端口统一在此维护，启动与节点登记共用同一份配置）
MASTER_HOST = os.environ.get("TIMERSYS_MASTER_HOST", "0.0.0.0")                # 监听地址，配为通配地址时节点登记自动探测本机 IP
MASTER_PORT = int(os.environ.get("TIMERSYS_MASTER_PORT", 8000))                # 监听端口
MASTER_NAME = os.environ.get("TIMERSYS_MASTER_NAME", "")                       # 节点名称，留空取「主机名 + 主服务」
VERSION = os.environ.get("TIMERSYS_VERSION", "0.1.0")                          # 服务版本号，随节点信息入库

# 从服务配置（执行器进程，只执行主服务下发的任务，不提供页面与登录）
WORKER_HOST = os.environ.get("TIMERSYS_WORKER_HOST", "0.0.0.0")                # 监听地址，配为通配地址时节点登记自动探测本机 IP
WORKER_PORT = int(os.environ.get("TIMERSYS_WORKER_PORT", 8001))                # 监听端口，与主服务区分，避免同机部署时抢占端口
WORKER_NAME = os.environ.get("TIMERSYS_WORKER_NAME", "")                       # 节点名称，留空取「主机名 + 从服务」
WORKER_MAX_CONCURRENCY = int(os.environ.get("TIMERSYS_WORKER_MAX_CONCURRENCY", 4))   # 最大并发任务数，写入节点表供主服务调度

# 机器密钥（免登录获取机器数据用，由 SECRET_KEY 派生，无需存储）
MACHINE_KEY_HEADER = "X-Machine-Key"                                           # 携带机器密钥的请求头名称
MACHINE_KEY_SALT = "timersys-machine-key"                                      # 派生盐值，与 SECRET_KEY 共同决定密钥

# 执行器机器配置（心跳只写 Redis 并按超时自动过期，数据库不再保存心跳字段）
HEARTBEAT_TIMEOUT_SECONDS = int(os.environ.get("TIMERSYS_HEARTBEAT_TIMEOUT", 30))   # 心跳超时秒数，同时作为 Redis 心跳键的过期时间
WORKER_HEARTBEAT_SECONDS = int(os.environ.get("TIMERSYS_WORKER_HEARTBEAT", 10))      # 从服务上报心跳间隔秒数，需小于心跳超时
WORKER_HEARTBEAT_KEY_PREFIX = os.environ.get("TIMERSYS_WORKER_HEARTBEAT_KEY_PREFIX", "timersys:master:worker_heartbeat:")   # 心跳键前缀，后接 ip:port
WORKER_NODES_KEY = os.environ.get("TIMERSYS_WORKER_NODES_KEY", "timersys:master:worker_nodes")   # 从服务列表缓存键，命中则不查库
WORKER_NODES_CACHE_SECONDS = int(os.environ.get("TIMERSYS_WORKER_NODES_CACHE", 60))   # 列表缓存秒数，新节点注册后最迟这么久可见
MASTER_NODE_KEY = os.environ.get("TIMERSYS_MASTER_NODE_KEY", "timersys:master:master_node")   # 主服务节点缓存键，轮询接口命中则不查库
MASTER_NODE_CACHE_SECONDS = int(os.environ.get("TIMERSYS_MASTER_NODE_CACHE", 300))   # 主服务节点缓存秒数，到期回源刷新一次

# 主服务定时器配置（定时器跑在独立进程 master.scheduler_runner 中，采样节奏与前端轮询互不影响）
RUNTIME_SAMPLE_INTERVAL_SECONDS = int(os.environ.get("TIMERSYS_RUNTIME_SAMPLE_INTERVAL", 10))   # 本机性能采样间隔秒数
RUNTIME_HISTORY_KEY_PREFIX = os.environ.get("TIMERSYS_RUNTIME_HISTORY_KEY_PREFIX", "timersys:master:machine_runtime:")   # 性能历史序列键前缀，后接机器码；一台机器一份序列，跨机互不干扰
RUNTIME_SAMPLE_LOCK_PREFIX = os.environ.get("TIMERSYS_RUNTIME_SAMPLE_LOCK_PREFIX", "timersys:master:machine_runtime_lock:")   # 采样写入权键前缀，后接机器码；同机多实例每周期只允许一个落库
RUNTIME_HISTORY_SECONDS = int(os.environ.get("TIMERSYS_RUNTIME_HISTORY_SECONDS", 5 * 3600))   # 历史保留时长秒数，到期自动删除
RUNTIME_HISTORY_MAX = max(1, RUNTIME_HISTORY_SECONDS // max(1, RUNTIME_SAMPLE_INTERVAL_SECONDS) + 1)   # 按采样间隔推算最多保留的条数

# 默认超级管理员（仅当用户表为空时自动创建，生产环境务必通过环境变量覆盖）
DEFAULT_ADMIN_USERNAME = os.environ.get("TIMERSYS_ADMIN_USERNAME", "admin")
DEFAULT_ADMIN_PASSWORD = os.environ.get("TIMERSYS_ADMIN_PASSWORD", "admin123456")
DEFAULT_ADMIN_NICKNAME = os.environ.get("TIMERSYS_ADMIN_NICKNAME", "超级管理员")

# Redis 配置（异步客户端，连接池参数与 redis-py 一一对应）
REDIS_CONFIG = {
    "host": os.environ.get("TIMERSYS_REDIS_HOST", "192.168.10.10"),            # Redis 主机地址
    "port": int(os.environ.get("TIMERSYS_REDIS_PORT", 6379)),                  # Redis 端口
    "password": os.environ.get("TIMERSYS_REDIS_PASSWORD", "") or None,         # 密码，留空表示无密码
    "db": int(os.environ.get("TIMERSYS_REDIS_DB", 0)),                         # 数据库编号
    "max_connections": int(os.environ.get("TIMERSYS_REDIS_MAX_CONNECTIONS", 20)),   # 连接池最大连接数
    "decode_responses": True,                                                  # 自动解码，取出即为 str 而非 bytes
    "socket_connect_timeout": 5,                                               # 建连超时秒数
    "socket_timeout": 5,                                                       # 读写超时秒数
    "health_check_interval": 30,                                               # 空闲连接健康检查间隔秒数
}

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
                "allow_public_key_retrieval": True,                            # 允许在非加密连接上获取服务端公钥,认证缓存失效，首连需取公钥，否则报 2061 错误                                                             # MySQL 8 默认 caching_sha2_password，服务重启后
            },
            "minsize": 5,                                                      # 连接池最小连接数（默认 1)
            "maxsize": 20,                                                     # 连接池最大连接数（默认 5）建议设为 CPU核心数 × 2 + 磁盘数
        }
    },

    "apps": {
        "master": {
            "models": [                                                        # 模型路径（根目录 db_models，主服务与从服务共用）
                "db_models",
            ],
            "default_connection": "default",                                   # 默认连接
            "migrations": "db_models.migrations",                              # 迁移文件位置（随模型放在 db_models 下）
        }
    },
    "timezone": "Asia/Shanghai",                                               # 时区设置
}