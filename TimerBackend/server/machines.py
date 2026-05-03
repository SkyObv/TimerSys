from fastapi import FastAPI
from apps.machines.urls import router as machines_router
from tortoise.contrib.fastapi import register_tortoise
from server import settings
from fastapi.middleware.cors import CORSMiddleware
from server.initialize import machine_lifespan

def create_app() -> FastAPI:
    """执行器服务"""
    app = FastAPI(
        title="Machines API",
        lifespan=machine_lifespan,
    )
    # 中间键配置
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],                                                   # 允许所有域名访问（开发阶段用）
        allow_credentials=True,
        allow_methods=["*"],                                                   # 允许所有请求方法（GET, POST 等）
        allow_headers=["*"],                                                   # 允许所有请求头
    )
    # 配置数据库
    register_tortoise(
        app,
        config=settings.TORTOISE_ORM,
        add_exception_handlers=True,
    )
    # 注册路由
    app.include_router(machines_router)
    return app