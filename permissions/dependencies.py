"""FastAPI 依赖：基于中间件挂载的身份做强制鉴权"""
from fastapi import HTTPException, Request

import settings
from db_models import User
from .identity import ATTR_ERROR, ATTR_USER, ERROR_DISABLED, resolve_identity
from .machine_key import verify_machine_key


async def _load_user(request: Request):
    """优先取中间件已挂载的用户，未挂载时自行解析（便于直接调用视图函数）"""
    if hasattr(request.state, ATTR_USER):
        return getattr(request.state, ATTR_USER)
    user, _ = await resolve_identity(request)
    return user


async def optional_user(request: Request) -> User | None:
    """可选身份：未登录返回 None"""
    return await _load_user(request)


async def current_user(request: Request) -> User:
    """要求已登录，否则返回 401；账号被停用返回 403"""
    user = await _load_user(request)
    if user is None:
        error = getattr(request.state, ATTR_ERROR, None)
        if error == ERROR_DISABLED:                                            # 已认证但账号停用，语义上是 403 而非 401
            raise HTTPException(status_code=403, detail=error)
        raise HTTPException(status_code=401, detail=error or "缺少有效的访问令牌")
    return user


async def current_admin(request: Request) -> User:
    """要求当前用户为管理员，否则返回 403"""
    user = await current_user(request)
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="仅管理员可执行此操作")
    return user


async def machine_key_required(request: Request) -> None:
    """要求请求头携带有效机器密钥，否则返回 401

    仅校验签名派生值，不查用户表，供高频轮询与节点上报使用。
    """
    key = request.headers.get(settings.MACHINE_KEY_HEADER, "")
    if not verify_machine_key(key):
        raise HTTPException(status_code=401, detail="机器密钥无效")