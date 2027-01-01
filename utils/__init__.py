"""通用工具包：时间处理、分页、系统信息与 Redis 客户端，主服务与子服务共用"""
from .datetime_utils import as_utc, is_expired, seconds_since, utc_now
from .pagination import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, PageMeta, build_page_meta
from .redis_client import close_redis, get_pool, get_redis, init_redis
from .runtime_store import (
    count_runtime_samples,
    load_latest_runtime_sample,
    load_runtime_history,
    save_runtime_sample,
)
from .system_info import (
    collect_runtime_info,
    collect_system_info,
    get_cpu_cores,
    get_cpu_usage_percent,
    get_disk_status_mb,
    get_disk_total_mb,
    get_hostname,
    get_local_ip,
    get_machine_code,
    get_memory_status_mb,
    get_memory_total_mb,
    get_os_name,
    get_uptime_seconds,
    resolve_service_ip,
)

__all__ = [
    "DEFAULT_PAGE_SIZE",
    "MAX_PAGE_SIZE",
    "PageMeta",
    "as_utc",
    "build_page_meta",
    "close_redis",
    "collect_runtime_info",
    "collect_system_info",
    "count_runtime_samples",
    "get_cpu_cores",
    "get_cpu_usage_percent",
    "get_disk_status_mb",
    "get_disk_total_mb",
    "get_hostname",
    "get_local_ip",
    "get_machine_code",
    "get_memory_status_mb",
    "get_memory_total_mb",
    "get_os_name",
    "get_pool",
    "get_redis",
    "get_uptime_seconds",
    "init_redis",
    "is_expired",
    "load_latest_runtime_sample",
    "load_runtime_history",
    "resolve_service_ip",
    "save_runtime_sample",
    "seconds_since",
    "utc_now",
]