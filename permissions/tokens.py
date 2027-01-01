"""令牌签发与校验：HS256 JWT，零第三方依赖"""
import base64
import hashlib
import hmac
import json
import time

from fastapi import HTTPException

import settings


def _b64url_encode(raw: bytes) -> str:
    """base64url 编码并去掉尾部填充"""
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("utf-8")


def _b64url_decode(text: str) -> bytes:
    """base64url 解码并补齐填充"""
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(signing_input: bytes) -> str:
    """用 SECRET_KEY 做 HS256 签名"""
    digest = hmac.new(settings.SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return _b64url_encode(digest)


def create_token(username: str, role: str) -> str:
    """签发 HS256 JWT"""
    header = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode("utf-8"))
    payload = _b64url_encode(json.dumps(
        {"sub": username, "role": role, "exp": int(time.time()) + settings.TOKEN_EXPIRE_SECONDS},
        separators=(",", ":"),
    ).encode("utf-8"))
    signing_input = f"{header}.{payload}".encode("utf-8")
    return f"{header}.{payload}.{_sign(signing_input)}"


def decode_token(token: str) -> dict:
    """校验签名与有效期并返回载荷"""
    try:
        header, payload, signature = token.split(".")
    except ValueError:
        raise HTTPException(status_code=401, detail="令牌格式错误")
    signing_input = f"{header}.{payload}".encode("utf-8")
    if not hmac.compare_digest(_sign(signing_input), signature):               # 常量时间比较，防时序侧信道
        raise HTTPException(status_code=401, detail="令牌签名无效")
    try:
        data = json.loads(_b64url_decode(payload))
    except ValueError:
        raise HTTPException(status_code=401, detail="令牌内容损坏")
    if int(data.get("exp", 0)) < int(time.time()):
        raise HTTPException(status_code=401, detail="令牌已过期")
    return data