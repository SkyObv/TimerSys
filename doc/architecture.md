# 系统架构设计

## 1. 总体架构

```mermaid
flowchart LR
    Client[客户端 / 运维人员] -->|REST API| API[FastAPI 主服务]
    API --> DB[(任务库 SQLite/MySQL)]
    API -->|写入/更新调度| Beat[Celery Beat 调度器]
    Beat -->|按计划投递| Broker[(Redis Broker)]
    API -->|手动触发| Broker
    Broker -->|消费任务| W1[Celery Worker 1]
    Broker -->|消费任务| W2[Celery Worker 2]
    Broker -->|消费任务| Wn[Celery Worker N]
    W1 --> Backend[(Redis Result Backend)]
    W2 --> Backend
    Wn --> Backend
    API -->|查询状态/结果| Backend
```

## 2. 主从职责划分

### 主节点（Master）

- **FastAPI 服务**：对外提供任务管理与调度接口，是唯一的控制入口。
- **Celery Beat**：周期性读取调度配置，向 Broker 投递任务消息，可部署为独立进程。
- **任务库**：保存任务定义（名称、类型、参数、调度表达式、超时、重试策略）与执行历史。

### 从节点（Slave / Worker）

- 消费 Broker 中的任务消息，按任务类型路由到对应的队列。
- 执行完成后将状态（`PENDING` / `STARTED` / `SUCCESS` / `FAILURE`）与结果写入 Result Backend。
- 无状态、可水平扩展：通过增加 Worker 实例提升并发能力。

## 3. 调度模型

支持三类调度方式：

| 类型 | 说明 | Celery 实现 |
| --- | --- | --- |
| 周期调度 | 固定间隔执行，如每 5 分钟 | `interval` 调度 |
| 日历调度 | 按 cron 表达式执行，如每天 02:00 | `crontab` 调度 |
| 一次性 / 手动 | API 触发，立即执行 | `apply_async` |

调度配置由 FastAPI 持久化，Beat 通过自定义 `Scheduler`（或定时同步接口）读取，实现"配置在库里、调度在 Beat 里"的模式，避免重启 Beat 才能生效。

## 4. 任务执行链路

```mermaid
sequenceDiagram
    participant C as 客户端
    participant A as FastAPI
    participant B as Celery Beat
    participant Q as Redis Broker
    participant W as Celery Worker
    participant R as Redis Backend
    participant D as 任务库

    C->>A: POST /tasks（创建任务 + 调度配置）
    A->>D: 写入任务定义
    B->>D: 周期性同步调度配置
    B->>Q: 到达执行时间，投递任务
    Q->>W: Worker 消费任务
    W->>R: 写入执行状态与结果
    A->>R: GET /executions/{id} 查询结果
    A-->>C: 返回执行记录
```

## 5. 可靠性设计

- **幂等性**：同一任务同一次触发生成唯一 `execution_id`，Worker 侧对重复消息做去重。
- **超时控制**：通过 `soft_time_limit` / `time_limit` 限制单次执行时长。
- **失败重试**：配置 `autoretry_for` 与 `retry_backoff`，并记录重试次数。
- **任务队列隔离**：按任务类型划分队列（如 `default`、`heavy`），避免长任务阻塞短任务。
- **可观测性**：统一日志格式 + 执行记录表 + Flower 监控面板。

## 6. 关键设计取舍

- **不使用 Celery 内置 Beat 的静态 `beat_schedule`**：改为数据库驱动，便于通过 API 动态增删调度。
- **API 与 Beat 分离部署**：Beat 单实例运行（避免重复投递），Worker 多实例运行。
- **结果后端使用 Redis**：满足高频读写；长期执行历史落库，便于审计与查询。