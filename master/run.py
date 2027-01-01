import logging

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from tortoise.contrib.fastapi import register_tortoise

import settings
from master.apps.login.urls import router as login_router
from master.apps.machine.urls import router as machine_router
from master.apps.pages.urls import router as pages_router
from master.lifespan import lifespan
from permissions import IdentityMiddleware


class NoCacheStaticFiles(StaticFiles):
    """静态资源：每次请求都让浏览器回源校验，避免改动后仍加载旧文件"""

    async def get_response(self, path: str, scope):
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = "no-cache"                          # 配合 ETag 走 304 校验，命中缓存也不额外传输
        return response

logging.basicConfig(                                                    # 应用日志输出到控制台，格式与 uvicorn 保持一致
    level=logging.INFO,
    format="%(levelname)s:     %(message)s",
)
logging.getLogger("tortoise").setLevel(logging.WARNING)                  # 屏蔽 ORM 启动日志，避免对象地址刷屏盖住业务信息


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
        generate_schemas=False,                                                # 表结构由迁移管理，不在启动时自动建表
        add_exception_handlers=True,                                           # 数据库报错，堆栈不返回
    )
    app.add_middleware(IdentityMiddleware)                                     # 身份解析：请求进入时先挂载 request.state.user
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],                                                   # 允许所有域名访问（开发阶段用）
        allow_credentials=True,
        allow_methods=["*"],                                                   # 允许所有请求方法（GET, POST 等）
        allow_headers=["*"],                                                   # 允许所有请求头
    )
    # 注册路由（接口与页面分开注册，页面路由集中在 master/apps/pages 下）
    app.include_router(login_router)                                           # 登录认证接口
    app.include_router(machine_router)                                         # 机器管理接口
    app.include_router(pages_router)                                           # 页面渲染路由
    app.mount(settings.STATIC_URL, NoCacheStaticFiles(directory=settings.STATIC_DIR), name="static")   # 静态资源
    return app


app = create_app()

if __name__ == "__main__":
    uvicorn.run(app, host=settings.MASTER_HOST, port=settings.MASTER_PORT)