# TimerSys

主从式定时调度任务系统。主服务提供页面与调度中心，从服务只负责执行，主从之间通过 HTTP 心跳上报 + Redis 共享运行状态协作。

- 主服务一台机器只允许一个，从服务可分布在多台机器、每台机器可运行多个实例
- 服务实例按 `ip:port` 唯一标识，机器维度按 `machine_code`（网卡 MAC 摘要）归组
- 心跳与运行状态只存 Redis 并按 TTL 自动过期，数据库不保存心跳字段
- 机器数据接口凭无状态机器密钥访问，不查用户表

## 文档

| 文档 | 内容 |
|---|---|
| [整体流程](doc/整体流程.md) | 部署形态、进程职责、启动流程、页面数据链路、性能采样链路、Redis 键清单、数据库、关键参数、部署约束 |
| [心跳流程](doc/心跳流程.md) | 心跳时序、上报内容、判活与状态推算、列表缓存、异常处理、鉴权、手动验证步骤 |

## 部署形态

| 进程 | 启动命令 | 监听端口 | 职责 |
|---|---|---|---|
| 主服务 Web | `python -m master.run` | 8000 | 页面、登录、机器数据接口、接收心跳 |
| 主服务定时器 | `python -m master.scheduler_runner` | 无 | 每 10 秒采集本机性能写 Redis |
| 从服务 | `python worker\run.py` | 8001（可配） | 登记节点、上报心跳、采集本机性能 |

从服务是单进程：Web 接口与两个定时任务（心跳上报、性能采样）同在一个进程的事件循环内。主服务保持双进程，定时器独立运行。

## 快速开始

```powershell
# 安装依赖
.\.venv\Scripts\pip.exe install -r requirements.txt

# 执行数据库迁移
.\.venv\Scripts\tortoise.exe -c settings.TORTOISE_ORM migrate

# 启动主服务 Web 进程（登记主服务节点）
python -m master.run

# 启动主服务定时器进程（开始采集性能）
python -m master.scheduler_runner

# 启动从服务（登记节点 + 上报心跳 + 采集性能）
python worker\run.py
```

启动顺序：主服务 Web → 主服务定时器 → 从服务。从服务内部顺序由 lifespan 保证，无需人工干预。

## 目录结构

```
master/             主服务：页面、接口、定时器进程入口
  apps/             业务模块（登录、机器管理等）
  scheduler_task/   主服务定时任务（性能采样）
  templates/        Jinja2 模板
  static/           前端静态资源
worker/             从服务：节点登记、心跳上报、性能采样
utils/              通用工具：Redis 客户端、系统信息、节点缓存、性能历史
db_models/          数据库模型与迁移
permissions/        鉴权依赖与机器密钥
doc/                流程文档
settings.py         全部配置项
```

## 配置

所有配置通过环境变量覆盖，默认值见 [settings.py](settings.py)。

必须关注的三项：

| 环境变量 | 说明 |
|---|---|
| `TIMERSYS_SECRET_KEY` | 机器密钥由它派生，**主从必须一致**，不一致会稳定 401 |
| `TIMERSYS_REDIS_HOST` / `TIMERSYS_REDIS_PORT` | 从服务也需连 Redis 用于性能采样，连不上时采样跳过、心跳与登记仍正常 |
| `TIMERSYS_WORKER_PORT` | 同机部署多个从服务时必须区分端口 |

其余心跳超时、上报间隔、缓存时长、采样间隔等参数见 settings.py 中的注释。

## 关键约束

1. 主从 `SECRET_KEY` 必须一致
2. 从服务严禁用 `uvicorn --workers` 多进程启动，否则每个进程各起一份定时器，重复上报心跳与采样
3. 数据库表结构由迁移管理，启动时不自动建表
4. 主服务定时器进程不初始化 ORM，只依赖 Redis，数据库故障不影响性能采样