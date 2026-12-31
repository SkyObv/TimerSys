# 部署与运行

## 1. 环境依赖

- Python 3.10+
- Redis 6+（Broker + Result Backend）
- 可选：MySQL / PostgreSQL（生产环境替换 SQLite）

## 2. 安装

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install fastapi uvicorn celery redis sqlalchemy pydantic-settings
```

## 3. 启动各服务

| 服务 | 命令 | 说明 |
| --- | --- | --- |
| Redis | 按本机安装方式启动 | 需先于其他服务启动 |
| FastAPI | `uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload` | 主服务，提供 API |
| Celery Worker | `celery -A app.celery_app worker -Q default,heavy -l info --concurrency 4` | 从节点，可多实例 |
| Celery Beat | `celery -A app.celery_app beat -l info` | 调度器，**只允许单实例** |
| Flower（可选） | `celery -A app.celery_app flower --port 5555` | Worker 监控面板 |

## 4. 环境变量

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `REDIS_URL` | `redis://127.0.0.1:6379/0` | Broker 地址 |
| `RESULT_BACKEND` | `redis://127.0.0.1:6379/1` | 结果后端地址 |
| `DATABASE_URL` | `sqlite:///./timersys.db` | 任务库连接串 |
| `TIMEZONE` | `Asia/Shanghai` | 调度时区 |
| `WORKER_CONCURRENCY` | `4` | 单 Worker 并发数 |

## 5. 部署拓扑建议

- **开发环境**：Redis、API、Worker、Beat 均在本机，`--reload` 与 `--autoreload` 开启。
- **生产环境**：
  - Redis 独立部署并开启持久化（AOF）。
  - Beat 单实例 + 进程守护（systemd / supervisor / Docker restart policy）。
  - Worker 多实例横向扩展，按队列划分机器资源。
  - API 使用 `uvicorn` 多 worker 或部署在 Nginx 之后。

## 6. 常见问题

- **任务重复执行**：检查 Beat 是否启动了多个实例。
- **任务一直 PENDING**：检查 Worker 是否订阅了对应队列、Redis 是否可达。
- **修改调度后未生效**：确认 Beat 的调度同步周期，或手动调用同步接口。