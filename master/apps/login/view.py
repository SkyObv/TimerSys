import base64
import hashlib
import hmac
import json
import time
from datetime import datetime, timezone

from fastapi import HTTPException

import settings
from .models import User
from .serilizes import CreateUserRequestSerializes, EnableUserRequestSerializes, LoginRequestSerializes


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
    """签发 HS256 JWT，零第三方依赖"""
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


async def get_current_user_view(request):
    """从 Authorization 头解析当前登录用户"""
    authorization = request.headers.get("Authorization", "")
    if not authorization.startswith(settings.AUTH_PREFIX):
        raise HTTPException(status_code=401, detail="缺少访问令牌")
    payload = decode_token(authorization[len(settings.AUTH_PREFIX):].strip())
    user = await User.filter(username=payload.get("sub")).first()
    if user is None:
        raise HTTPException(status_code=401, detail="用户不存在")
    if not user.can_login:
        raise HTTPException(status_code=403, detail="账号尚未启用")
    return user


async def require_admin_view(request):
    """要求当前用户为管理员，否则拒绝"""
    user = await get_current_user_view(request)
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="仅管理员可执行此操作")
    return user


async def ensure_default_admin_view():
    """空库时创建默认超级管理员，保证系统首次部署即可登录"""
    if await User.all().exists():
        return None
    user = User(
        username=settings.DEFAULT_ADMIN_USERNAME,
        nickname=settings.DEFAULT_ADMIN_NICKNAME,
        role=User.ROLE_ADMIN,
        is_active=True,
        is_superuser=True,
    )
    user.set_password(settings.DEFAULT_ADMIN_PASSWORD)
    await user.save()
    return user


async def create_user_view(data: CreateUserRequestSerializes, request):
    """创建账号：仅管理员可用，创建后直接启用"""
    await require_admin_view(request)
    if await User.filter(username=data.username).exists():
        raise HTTPException(status_code=409, detail="用户名已存在")
    user = User(
        username=data.username,
        nickname=data.nickname,
        role=data.role,
        is_active=True,
        is_superuser=False,
    )
    user.set_password(data.password)
    await user.save()
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "is_active": user.is_active,
        "message": "账号创建成功，可直接登录",
    }


async def login_view(data: LoginRequestSerializes):
    """账号登录：校验密码与启用状态，签发访问令牌"""
    user = await User.filter(username=data.username).first()
    if user is None or not user.verify_password(data.password):
        raise HTTPException(status_code=401, detail="用户名或密码错误")          # 统一提示，避免暴露账号是否存在
    if not user.can_login:
        raise HTTPException(status_code=403, detail="账号尚未启用，请联系管理员审批")
    user.last_login = datetime.now(timezone.utc)
    await user.save(update_fields=["last_login"])
    return {
        "access_token": create_token(user.username, user.role),
        "token_type": settings.TOKEN_TYPE,
        "expires_in": settings.TOKEN_EXPIRE_SECONDS,
        "user": user,
    }


async def get_current_user_info_view(request):
    """获取当前登录用户信息"""
    return await get_current_user_view(request)


async def get_all_users_view(page: int, page_size: int, request):
    """获取用户列表，支持分页，仅管理员可用"""
    await require_admin_view(request)
    page = max(page, 1)
    page_size = min(max(page_size, 1), 100)
    total = await User.all().count()
    all_page = max((total + page_size - 1) // page_size, 1)
    users = await User.all().offset((page - 1) * page_size).limit(page_size)
    base = f"{str(request.base_url).rstrip('/')}/login/get/all"
    return {
        "now_page": page,
        "all_page": all_page,
        "all_data": total,
        "next_page": f"{base}?page={page + 1}&page_size={page_size}" if page < all_page else None,
        "last_page": f"{base}?page={page - 1}&page_size={page_size}" if page > 1 else None,
        "data": users,
    }


async def enable_user_view(data: EnableUserRequestSerializes, request):
    """启用或禁用账号，仅管理员可用"""
    await require_admin_view(request)
    user = await User.filter(id=data.user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    if user.is_superuser and not data.is_active:
        raise HTTPException(status_code=403, detail="不能禁用超级管理员")
    user.is_active = data.is_active
    await user.save(update_fields=["is_active"])
    return {"id": user.id, "username": user.username, "is_active": user.is_active}