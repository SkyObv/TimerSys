"""权限包：令牌签发校验、身份解析中间件、鉴权依赖与机器密钥"""
from .dependencies import current_admin, current_user, machine_key_required, optional_user
from .identity import ATTR_ERROR, ATTR_USER, ERROR_DISABLED, resolve_identity
from .machine_key import generate_machine_key, verify_machine_key
from .middleware import IdentityMiddleware
from .tokens import create_token, decode_token

__all__ = [
    "ATTR_ERROR",
    "ATTR_USER",
    "ERROR_DISABLED",
    "IdentityMiddleware",
    "create_token",
    "current_admin",
    "current_user",
    "decode_token",
    "generate_machine_key",
    "machine_key_required",
    "optional_user",
    "resolve_identity",
    "verify_machine_key",
]