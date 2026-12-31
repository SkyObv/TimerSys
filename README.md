# TimerSys 文档

TimerSys 是一个基于 **FastAPI + Celery** 的主从式定时调度任务系统：FastAPI 作为主服务负责任务管理与调度下发，Celery Worker 作为从节点负责实际执行任务。