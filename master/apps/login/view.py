from fastapi import HTTPException

import settings
from db_models import User
from permissions import create_token, current_admin, current_user
from utils import build_page_meta, utc_now
from .serilizes import CreateUserRequestSerializes, EnableUserRequestSerializes, LoginRequestSerializes


async def get_current_user_view(request):
    """获取当前登录用户（身份由 IdentityMiddleware 解析并挂载到 request.state）"""
    return await current_user(request)


async def require_admin_view(request):
    """要求当前用户为管理员（身份由 IdentityMiddleware 解析并挂载到 request.state）"""
    return await current_admin(request)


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
    user.last_login = utc_now()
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
    total = await User.all().count()
    meta = build_page_meta(page, page_size, total, f"{str(request.base_url).rstrip('/')}/login/get/all")
    users = await User.all().offset(meta.offset).limit(meta.page_size)
    return {**meta.to_dict(), "data": users}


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