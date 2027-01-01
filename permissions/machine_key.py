"""机器密钥：由 SECRET_KEY 按固定规则派生的无状态密钥，不存储、不查库

用途：机器数据类接口（性能采集、节点上报）凭密钥即可访问，免去每次请求查用户表。
密钥由 SECRET_KEY 与盐值经 HMAC-SHA256 派生，同一部署内恒定；更换 SECRET_KEY 即全部失效。
"""
import hashlib
import hmac

import settings


def generate_machine_key() -> str:
    """派生机器密钥：固定规则、无随机量，服务端每次算出的结果相同"""
    return hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        settings.MACHINE_KEY_SALT.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_machine_key(key: str | None) -> bool:
    """校验机器密钥，常量时间比较防时序侧信道"""
    if not key:
        return False
    return hmac.compare_digest(generate_machine_key(), key)