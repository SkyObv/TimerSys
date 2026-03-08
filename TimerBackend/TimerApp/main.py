import settings
from contextlib import asynccontextmanager
from fastapi import FastAPI
from tortoise import Tortoise
# 路由导入
from UserApi.urls import userRouter                                                     # 导入用户模块路由

# 创建fastapi应用生命周期
@asynccontextmanager
async def lifespan(app: FastAPI):
    await Tortoise.init(config=settings.TORTOISE_ORM)                               # 加载数据库配置文件，建立连接
    yield
    await Tortoise.close_connections()                                              # 关闭数据库

def create_app():
    app = FastAPI(
        title='Timer',
        lifespan=lifespan,
    )
    # 路由注册
    app.include_router(userRouter, prefix="/user", tags=["用户管理"])                # 用户路由注册
    return app