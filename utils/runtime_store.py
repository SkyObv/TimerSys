"""机器性能历史：定时器按采样间隔追加写入 Redis，接口进程按需读取

性能数据按机器码分键，一台机器一份历史序列：同机多实例共用一个键，
跨机器各用各的键，因此多机部署时彼此完全隔离。
同一台机器上可能同时运行主服务与多个从服务实例，它们采集到的整机指标相同，
为避免同一采样周期被重复写入多份，落库前先抢占该周期的写入权，只有抢到的实例真正写入。
"""
import json
import logging

import settings
from .datetime_utils import utc_now
from .redis_client import get_redis

logger = logging.getLogger(__name__)

_write_failed = False                                                          # 连续写入失败只记一次日志，恢复后再重新告警


def history_key(machine_code: str) -> str:
    """性能历史键：按机器码隔离，同一台机器的所有实例共用一个键"""
    return f"{settings.RUNTIME_HISTORY_KEY_PREFIX}{machine_code}"


def sample_lock_key(machine_code: str) -> str:
    """采样写入权键：一台机器一个键，抢占成功后按采样间隔自动过期"""
    return f"{settings.RUNTIME_SAMPLE_LOCK_PREFIX}{machine_code}"


async def _acquire_sample_lock(machine_code: str) -> bool:
    """抢占当前采样周期的写入权，同一台机器每个周期只允许一个实例成功

    锁键按机器码固定，过期时间即采样间隔：任意一个采样间隔内最多只有一次
    SET NX 成功，因此每个周期最多一条记录落库，锁到期后下一周期重新竞争。
    不用时间桶分键，是因为桶宽等于采样间隔时，两个实例的采样时刻若恰好落在
    桶边界两侧，就会每轮都各写一条，去重彻底失效；固定键加 TTL 没有这个边界问题。
    跨机器机器码不同，键名不同，不需要互斥。
    """
    interval = max(1, settings.RUNTIME_SAMPLE_INTERVAL_SECONDS)
    try:
        acquired = await get_redis().set(
            sample_lock_key(machine_code),
            1,
            nx=True,
            ex=interval,
        )
    except Exception as exc:                                                   # noqa: BLE001
        logger.warning("采样写入权抢占失败 | 机器=%s 错误=%s", machine_code, exc)
        return False
    return bool(acquired)


async def save_runtime_sample(machine_code: str, metrics: dict) -> bool:
    """追加一条性能采样到该机器的历史序列，附带采集时间

    先抢写入权再落库：抢不到说明本周期同机已有实例写过，直接跳过，不产生重复记录。
    用 List 保存时间序列：每次追加到尾部，同时裁掉超出保留时长的旧数据，
    并对整个键设 TTL，使定时器进程停止后历史也能在保留时长到期时自动消失。
    """
    global _write_failed
    if not await _acquire_sample_lock(machine_code):
        return False

    payload = {"collected_at": utc_now().isoformat(), **metrics}
    key = history_key(machine_code)
    try:
        redis = get_redis()
        async with redis.pipeline(transaction=False) as pipe:                   # 批量下发，减少往返；追加与裁剪无强事务要求
            pipe.rpush(key, json.dumps(payload, ensure_ascii=False))
            pipe.ltrim(key, -settings.RUNTIME_HISTORY_MAX, -1)   # 只保留最近 N 条
            pipe.expire(key, settings.RUNTIME_HISTORY_SECONDS)   # 停止写入后整段历史到期删除
            await pipe.execute()
    except Exception as exc:                                                   # noqa: BLE001
        if not _write_failed:
            logger.warning("性能采样写入 Redis 失败 | 机器=%s 错误=%s", machine_code, exc)
            _write_failed = True
        return False
    if _write_failed:
        logger.info("性能采样写入 Redis 已恢复")
        _write_failed = False
    return True


async def load_runtime_history(machine_code: str, limit: int | None = None) -> list[dict]:
    """读取指定机器的性能历史，按时间从旧到新排列，无数据或 Redis 异常时返回空列表"""
    try:
        raw_items = await get_redis().lrange(
            history_key(machine_code),
            -limit if limit else 0,
            -1,
        )
    except Exception as exc:                                                   # noqa: BLE001
        logger.warning("性能历史读取 Redis 失败 | 机器=%s 错误=%s", machine_code, exc)
        return []
    samples: list[dict] = []
    for raw in raw_items:
        try:
            samples.append(json.loads(raw))
        except (TypeError, ValueError) as exc:
            logger.warning("性能历史条目解析失败，已跳过 | 机器=%s 错误=%s", machine_code, exc)
    return samples


async def load_latest_runtime_sample(machine_code: str) -> dict | None:
    """读取指定机器最新一条性能采样，无数据或 Redis 异常时返回 None"""
    try:
        raw = await get_redis().lindex(history_key(machine_code), -1)
    except Exception as exc:                                                   # noqa: BLE001
        logger.warning("性能采样读取 Redis 失败 | 机器=%s 错误=%s", machine_code, exc)
        return None
    if not raw:
        return None
    try:
        return json.loads(raw)
    except (TypeError, ValueError) as exc:
        logger.warning("性能采样解析失败 | 机器=%s 错误=%s", machine_code, exc)
        return None


async def count_runtime_samples(machine_code: str) -> int:
    """指定机器历史序列中的采样条数，Redis 异常时返回 0"""
    try:
        return await get_redis().llen(history_key(machine_code))
    except Exception as exc:                                                   # noqa: BLE001
        logger.warning("性能历史长度读取失败 | 机器=%s 错误=%s", machine_code, exc)
        return 0