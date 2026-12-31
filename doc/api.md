# API 设计

基础路径：`/api/v1`，统一返回 JSON，错误采用标准 HTTP 状态码 + `detail` 字段。

## 1. 任务管理

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/tasks` | 任务列表（支持分页、状态筛选） |
| POST | `/tasks` | 创建任务 |
| GET | `/tasks/{task_id}` | 任务详情 |
| PUT | `/tasks/{task_id}` | 更新任务 |
| DELETE | `/tasks/{task_id}` | 删除任务 |

### 创建任务请求体

```json
{
  "name": "每日数据同步",
  "task_type": "sync_data",
  "params": {"source": "mysql", "target": "warehouse"},
  "schedule": {
    "kind": "crontab",
    "expression": "0 2 * * *",
    "timezone": "Asia/Shanghai"
  },
  "timeout": 600,
  "max_retries": 3,
  "enabled": true
}
```

- `schedule.kind`：`interval` / `crontab` / `none`
- `schedule.expression`：crontab 表达式，或 interval 秒数（字符串）

## 2. 调度与触发

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/tasks/{task_id}/trigger` | 立即执行一次（手动触发） |
| POST | `/tasks/{task_id}/enable` | 启用调度 |
| POST | `/tasks/{task_id}/disable` | 停用调度 |
| GET | `/tasks/{task_id}/next-run` | 查询下次执行时间 |

## 3. 执行记录

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/executions` | 执行记录列表（按任务、状态、时间范围筛选） |
| GET | `/executions/{execution_id}` | 单次执行详情（状态、耗时、结果、异常栈） |
| POST | `/executions/{execution_id}/revoke` | 撤销正在排队/运行的任务 |

### 执行记录状态

| 状态 | 含义 |
| --- | --- |
| `PENDING` | 已投递，等待 Worker 消费 |
| `STARTED` | Worker 已开始执行 |
| `SUCCESS` | 执行成功 |
| `FAILURE` | 执行失败（含异常信息） |
| `REVOKED` | 已撤销 |
| `RETRY` | 失败重试中 |

## 4. 系统状态

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/health` | 主服务健康检查 |
| GET | `/workers` | 在线 Worker 列表（基于 Celery inspect） |
| GET | `/stats` | 队列长度、执行成功率等统计 |