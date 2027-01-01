"""身份解析中间件：请求进入时先解析身份并挂载到请求对象"""
from starlette.middleware.base import BaseHTTPMiddleware

from .identity import ATTR_ERROR, ATTR_USER, resolve_identity


class IdentityMiddleware(BaseHTTPMiddleware):
    """把当前登录用户挂载到 request.state.user

    只解析、不拦截：未携带令牌或令牌无效时挂载 None，请求继续执行。
    强制鉴权由 permissions.dependencies 中的依赖完成，
    这样登录页、静态资源等公开请求不会被误拦。
    """

    async def dispatch(self, request, call_next):
        user, error = await resolve_identity(request)
        setattr(request.state, ATTR_USER, user)
        setattr(request.state, ATTR_ERROR, error)
        return await call_next(request)