from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class UserSerializes(BaseModel):
    """用户信息"""
    id: int
    username: str
    nickname: Optional[str]
    role: str
    is_active: bool
    is_superuser: bool
    last_login: Optional[datetime]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GetAllUserSerializes(BaseModel):
    """获取所有用户信息"""
    now_page: int
    all_page: int
    all_data: int
    next_page: Optional[str]
    last_page: Optional[str]
    data: list[UserSerializes]


class CreateUserRequestSerializes(BaseModel):
    """创建账号请求体（仅管理员可用）"""
    username: str = Field(min_length=3, max_length=32, description="登录账号")
    password: str = Field(min_length=6, max_length=64, description="登录密码")
    nickname: Optional[str] = Field(default=None, max_length=64, description="昵称")
    role: Literal["admin", "user"] = Field(default="user", description="角色：admin 管理员 / user 普通用户")


class CreateUserResponseSerializes(BaseModel):
    """创建账号响应"""
    id: int
    username: str
    role: str
    is_active: bool
    message: str


class LoginRequestSerializes(BaseModel):
    """登录请求体"""
    username: str = Field(description="登录账号")
    password: str = Field(description="登录密码")


class LoginResponseSerializes(BaseModel):
    """登录响应：访问令牌 + 用户信息"""
    access_token: str
    token_type: str
    expires_in: int
    user: UserSerializes


class EnableUserRequestSerializes(BaseModel):
    """启用/禁用账号请求体"""
    user_id: int = Field(description="目标用户 ID")
    is_active: bool = Field(description="True 启用 / False 禁用")


class EnableUserResponseSerializes(BaseModel):
    """启用/禁用账号响应"""
    id: int
    username: str
    is_active: bool