"""本机性能历史：定时器进程按采样间隔追加写入 Redis，接口进程按需读取，两个进程通过它共享数据"""
import json
import logging

import settings
from .datetime_utils import utc_now
from .redis_client import get_redis

logger = logging.getLogger(__name__)

_write_failed = False                                                          # 连续写入失败只记一次日志，恢复后再重新告警


async def save_runtime_sample(metrics: dict) -> bool:
    """追加一条性能采样到历史序列，附带采集时间

    用 List 保存时间序列：每次追加到尾部，同时裁掉超出保留时长的旧数据，
    并对整个键设 TTL，使定时器进程停止后历史也能在保留时长到期时自动消失。
    """
    global _write_failed
    payload = {"collected_at": utc_now().isoformat(), **metrics}
    try:
        redis = get_redis()
        async with redis.pipeline(transaction=False) as pipe:                   # 批量下发，减少往返；追加与裁剪无强事务要求
            pipe.rpush(settings.RUNTIME_HISTORY_KEY, json.dumps(payload, ensure_ascii=False))
            pipe.ltrim(settings.RUNTIME_HISTORY_KEY, -settings.RUNTIME_HISTORY_MAX, -1)   # 只保留最近 N 条
            pipe.expire(settings.RUNTIME_HISTORY_KEY, settings.RUNTIME_HISTORY_SECONDS)   # 停止写入后整段历史到期删除
            await pipe.execute()
    except Exception as exc:                                                   # noqa: BLE001
        if not _write_failed:
            logger.warning("性能采样写入 Redis 失败 | 错误=%s", exc)
            _write_failed = True
        return False
    if _write_failed:
        logger.info("性能采样写入 Redis 已恢复")
        _write_failed = False
    return True


async def load_runtime_history(limit: int | None = None) -> list[dict]:
    """读取性能历史，按时间从旧到新排列，无数据或 Redis 异常时返回空列表"""
    try:
        raw_items = await get_redis().lrange(
            settings.RUNTIME_HISTORY_KEY,
            -limit if limit else 0,
            -1,
        )
    except Exception as exc:                                                   # noqa: BLE001
        logger.warning("性能历史读取 Redis 失败 | 错误=%s", exc)
        return []
    samples: list[dict] = []
    for raw in raw_items:
        try:
            samples.append(json.loads(raw))
        except (TypeError, ValueError) as exc:
            logger.warning("性能历史条目解析失败，已跳过 | 错误=%s", exc)
    return samples


async def load_latest_runtime_sample() -> dict | None:
    """读取最新一条性能采样，无数据或 Redis 异常时返回 None"""
    try:
        raw = await get_redis().lindex(settings.RUNTIME_HISTORY_KEY, -1)
    except Exception as exc:                                                   # noqa: BLE001
        logger.warning("性能采样读取 Redis 失败 | 错误=%s", exc)
        return None
    if not raw:
        return None
    try:
        return json.loads(raw)
    except (TypeError, ValueError) as exc:
        logger.warning("性能采样解析失败 | 错误=%s", exc)
        return None


async def count_runtime_samples() -> int:
    """历史序列中的采样条数，Redis 异常时返回 0"""
    try:
        return await get_redis().llen(settings.RUNTIME_HISTORY_KEY)
    except Exception as exc:                                                   # noqa: BLE001
        logger.warning("性能历史长度读取失败 | 错误=%s", exc)
        return 0