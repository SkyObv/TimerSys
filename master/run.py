from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from tortoise.contrib.fastapi import register_tortoise

import settings
from master.apps.login.urls import router as login_router
from master.apps.login.view import ensure_default_admin_view
from master.apps.pages.urls import router as pages_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await ensure_default_admin_view()                                          # 空库时创建默认超级管理员
    yield


def create_app() -> FastAPI:
    """
    :return: FastAPI app
    """
    app = FastAPI(
        title="TimerSys 主服务 API",
        description="主从式定时调度任务系统的主服务，负责任务管理与调度下发",
        lifespan=lifespan,
    )
    register_tortoise(                                                         # 数据库挂载
        app,
        config=settings.TORTOISE_ORM,                                          # 数据库配置字典
        generate_schemas=True,                                                 # 自动建表
        add_exception_handlers=True,                                           # 数据库报错，堆栈不返回
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],                                                   # 允许所有域名访问（开发阶段用）
        allow_credentials=True,
        allow_methods=["*"],                                                   # 允许所有请求方法（GET, POST 等）
        allow_headers=["*"],                                                   # 允许所有请求头
    )
    # 注册路由（接口与页面分开注册，页面路由集中在 master/apps/pages 下）
    app.include_router(login_router)                                           # 登录认证接口
    app.include_router(pages_router)                                           # 页面渲染路由
    app.mount(settings.STATIC_URL, StaticFiles(directory=settings.STATIC_DIR), name="static")   # 静态资源
    return app


app = create_app()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)