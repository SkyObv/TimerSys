import logging

import uvicorn
from fastapi import FastAPI
from tortoise.contrib.fastapi import register_tortoise

import settings
from worker.lifespan import lifespan

logging.basicConfig(                                                           # 应用日志输出到控制台，格式与 uvicorn 保持一致
    level=logging.INFO,
    format="%(levelname)s:     %(message)s",
)
logging.getLogger("tortoise").setLevel(logging.WARNING)                        # 屏蔽 ORM 启动日志，避免对象地址刷屏盖住业务信息


def create_app() -> FastAPI:
    """
    :return: FastAPI app
    """
    app = FastAPI(
        title="TimerSys 从服务 API",
        description="主从式定时调度任务系统的从服务，负责执行主服务下发的任务",
        lifespan=lifespan,
    )
    register_tortoise(                                                         # 数据库挂载，与主服务共用同一套模型
        app,
        config=settings.TORTOISE_ORM,                                          # 数据库配置字典
        generate_schemas=False,                                                # 表结构由迁移管理，不在启动时自动建表
        add_exception_handlers=True,                                           # 数据库报错，堆栈不返回
    )
    # 注册路由：从服务不提供页面与登录，任务接收等接口后续在 worker/apps 下新增并在此挂载
    return app


app = create_app()

if __name__ == "__main__":
    # 从服务为单进程部署：Web 接口与心跳定时器同在本进程内运行。
    # 严禁改用 uvicorn --workers 多进程启动，否则每个进程都会启动一份定时器并重复上报心跳。
    uvicorn.run(app, host=settings.WORKER_HOST, port=settings.WORKER_PORT)