import hashlib
import hmac
import os

from tortoise import fields
from tortoise.models import Model

PASSWORD_ALGORITHM = "pbkdf2_sha256"                                           # 密码哈希算法
PASSWORD_ITERATIONS = 260000                                                   # 迭代次数
SALT_BYTES = 16                                                                # 盐长度（字节）


def hash_password(raw_password: str) -> str:
    """生成密码哈希串，格式：算法$迭代次数$盐$哈希"""
    salt = os.urandom(SALT_BYTES).hex()
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        raw_password.encode("utf-8"),
        salt.encode("utf-8"),
        PASSWORD_ITERATIONS,
    ).hex()
    return f"{PASSWORD_ALGORITHM}${PASSWORD_ITERATIONS}${salt}${digest}"



class User(Model):
    """用户表：管理员与普通用户，账号只能由管理员创建"""
    ROLE_ADMIN = "admin"                                                       # 管理员
    ROLE_USER = "user"                                                         # 普通用户

    id = fields.IntField(pk=True)
    username = fields.CharField(max_length=32, unique=True, description="登录账号")
    password = fields.CharField(max_length=255, description="密码哈希串（不存明文）")
    nickname = fields.CharField(max_length=64, null=True, description="昵称")
    role = fields.CharField(
        max_length=16,
        default=ROLE_USER,
        choices=[(ROLE_ADMIN, "管理员"), (ROLE_USER, "普通用户")],
        description="角色：admin 管理员 / user 普通用户"
    )
    is_active = fields.BooleanField(default=False, description="是否启用，管理员创建后默认启用")
    is_superuser = fields.BooleanField(default=False, description="超级管理员，拥有最高权限")
    last_login = fields.DatetimeField(null=True, description="最后登录时间")
    created_at = fields.DatetimeField(auto_now_add=True, description="创建时间")
    updated_at = fields.DatetimeField(auto_now=True, description="更新时间")

    class Meta:
        table = "login_user"
        ordering = ["-id"]

    def __str__(self):
        return f"{self.username}({self.role})"

    @property
    def is_admin(self) -> bool:
        """是否为管理员角色"""
        return self.role == self.ROLE_ADMIN

    @property
    def can_login(self) -> bool:
        """是否允许登录：必须是已注册且启用的账号"""
        return self.is_active

    def set_password(self, raw_password: str) -> None:
        """设置密码（内部自动哈希）"""
        self.password = hash_password(raw_password)

    def verify_password(self, raw_password: str) -> bool:
        """校验密码"""
        try:
            algorithm, iterations, salt, digest = self.password.split("$")
        except ValueError:
            return False
        if algorithm != PASSWORD_ALGORITHM:
            return False
        computed = hashlib.pbkdf2_hmac(
            "sha256",
            raw_password.encode("utf-8"),
            salt.encode("utf-8"),
            int(iterations),
        ).hex()
        return hmac.compare_digest(computed, digest)