from fastapi import APIRouter, Request

from .serilizes import (
    CreateUserRequestSerializes,
    CreateUserResponseSerializes,
    EnableUserRequestSerializes,
    EnableUserResponseSerializes,
    GetAllUserSerializes,
    LoginRequestSerializes,
    LoginResponseSerializes,
    UserSerializes,
)
from .view import (
    create_user_view,
    enable_user_view,
    get_all_users_view,
    get_current_user_info_view,
    login_view,
)

router = APIRouter(
    prefix="/login",
    tags=["登录认证模块"],
)


@router.post(
    "/create",
    response_model=CreateUserResponseSerializes,
    summary="创建账号",
    description="仅管理员可用，需携带管理员令牌。账号创建后立即启用，可直接登录。",
)
async def create_user(
        data: CreateUserRequestSerializes,
        request: Request,
):
    """创建账号（仅管理员）"""
    return await create_user_view(data=data, request=request)


@router.post(
    "/login",
    response_model=LoginResponseSerializes,
    summary="账号登录",
    description="校验账号密码，成功返回访问令牌（Bearer Token），有效期 8 小时。",
)
async def login(data: LoginRequestSerializes):
    """账号登录"""
    return await login_view(data=data)


@router.get(
    "/me",
    response_model=UserSerializes,
    summary="获取当前登录用户信息",
    description="需在请求头携带 Authorization: Bearer <token>。",
)
async def get_current_user(request: Request):
    """获取当前登录用户信息"""
    return await get_current_user_info_view(request=request)


@router.get(
    "/get/all",
    response_model=GetAllUserSerializes,
    summary="获取用户列表",
    description="仅管理员可用，需携带管理员令牌。支持分页，每页最多 100 条。",
)
async def get_all_users(
        request: Request,
        page: int = 1,
        page_size: int = 10,
):
    """获取用户列表（仅管理员）"""
    return await get_all_users_view(page=page, page_size=page_size, request=request)


@router.post(
    "/enable",
    response_model=EnableUserResponseSerializes,
    summary="启用或禁用账号",
    description="仅管理员可用，需携带管理员令牌。用于停用或恢复某个账号的登录权限，超级管理员不可被禁用。",
)
async def enable_user(
        data: EnableUserRequestSerializes,
        request: Request,
):
    """启用或禁用账号（仅管理员）"""
    return await enable_user_view(data=data, request=request)