# TimerSys 文档

TimerSys 是一个基于 **FastAPI + Celery** 的主从式定时调度任务系统：FastAPI 作为主服务负责任务管理与调度下发，Celery Worker 作为从节点负责实际执行任务。

## 文档目录

| 文档 | 说明 |
| --- | --- |
| [architecture.md](./architecture.md) | 系统架构、主从调度流程、组件职责 |
| [api.md](./api.md) | REST API 设计（任务管理、调度、执行记录） |
| [deployment.md](./deployment.md) | 环境依赖、各服务启动方式、部署说明 |
| [development.md](./development.md) | 目录结构约定与开发规范 |

## 技术栈

| 组件 | 选型 | 作用 |
| --- | --- | --- |
| Web 框架 | FastAPI | 提供 REST API，管理任务与调度配置 |
| 异步任务 | Celery | 任务分发与执行（Worker 为从节点） |
| 定时调度 | Celery Beat | 按 cron / interval 周期性投递任务 |
| 消息中间件 | Redis（Broker） | 主从之间的任务队列 |
| 结果存储 | Redis（Backend） | 存放任务执行状态与返回值 |
| 持久化 | SQLAlchemy + SQLite/MySQL | 保存任务定义、调度配置与执行历史 |