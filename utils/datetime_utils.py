"""时间工具：统一 UTC 时间获取与时区归一化"""
from datetime import datetime, timezone


def utc_now() -> datetime:
    """当前 UTC 时间"""
    return datetime.now(timezone.utc)


def as_utc(value: datetime | None) -> datetime | None:
    """归一化为带时区的 UTC 时间

    MySQL 的 datetime 不存时区，读出来是 naive 对象，
    直接与 aware 时间相减会抛 TypeError，需按 UTC 补上时区。
    """
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def seconds_since(value: datetime | None) -> float | None:
    """距今已过去的秒数，无法计算时返回 None"""
    value = as_utc(value)
    if value is None:
        return None
    return (utc_now() - value).total_seconds()


def is_expired(value: datetime | None, timeout_seconds: int) -> bool:
    """是否已超过指定秒数未更新，value 为 None 时视为已过期"""
    elapsed = seconds_since(value)
    if elapsed is None:
        return True
    return elapsed > timeout_seconds