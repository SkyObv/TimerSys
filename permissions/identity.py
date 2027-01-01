"""身份解析：从请求中提取并校验登录用户"""
from fastapi import HTTPException

import settings
from db_models import User
from .tokens import decode_token

ATTR_USER = "user"                                                             # request.state 上挂载的用户对象属性名
ATTR_ERROR = "auth_error"                                                      # request.state 上挂载的鉴权失败原因属性名

ERROR_DISABLED = "账号已被停用"                                                # 账号停用的失败原因（区别于未认证）


async def resolve_identity(request):
    """解析请求身份，返回 (用户对象, 失败原因)

    静默解析，不抛异常：
    - 未携带令牌 -> (None, None)
    - 令牌无效或用户不可用 -> (None, 失败原因)
    - 解析成功 -> (用户对象, None)
    """
    authorization = request.headers.get("Authorization", "")
    if not authorization.startswith(settings.AUTH_PREFIX):
        return None, None
    token = authorization[len(settings.AUTH_PREFIX):].strip()
    if not token:
        return None, "令牌为空"
    try:
        payload = decode_token(token)
    except HTTPException as exc:
        return None, exc.detail
    user = await User.filter(username=payload.get("sub")).first()
    if user is None:
        return None, "用户不存在"
    if not user.can_login:
        return None, ERROR_DISABLED
    return user, None