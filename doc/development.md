# 开发规范

## 1. 目录结构约定

```text
TimerSys/
├── app/
│   ├── main.py            # FastAPI 入口
│   ├── celery_app.py      # Celery 实例与配置
│   ├── api/               # 路由层（tasks / executions / system）
│   ├── core/              # 配置、日志、数据库连接
│   ├── models/            # SQLAlchemy 模型
│   ├── schemas/           # Pydantic 模型
│   ├── services/          # 业务逻辑
│   └── tasks/             # Celery 任务定义
├── doc/                   # 项目文档
├── tests/                 # 单元测试
└── requirements.txt
```

## 2. 分层原则

- **api**：只做参数校验与响应组装，不写业务逻辑。
- **services**：承载业务规则，可被 API 与任务复用。
- **tasks**：只负责"执行动作"，通过 services 复用逻辑，避免逻辑重复。
- **core**：配置、数据库会话、日志等基础设施。

## 3. 代码风格

- 遵循 PEP 8，使用 `black` 格式化、`ruff` 静态检查。
- 类型注解必填，Pydantic 模型用于所有对外数据结构。
- 命名：模块 `snake_case`，类 `PascalCase`，常量 `UPPER_CASE`。

## 4. 任务定义规范

- 每个任务对应一个独立的 `task_type`，在注册表中集中登记。
- 任务参数使用 JSON 可序列化结构，禁止传 ORM 对象。
- 任务内部捕获异常并落库，保证执行记录完整。
- 长任务拆分或路由到 `heavy` 队列。

## 5. 提交规范

- 提交信息采用约定式格式：`feat: 新增任务触发接口`、`fix: 修复调度同步延迟`。
- 每个功能分支对应一个可运行状态，提交前跑通 `pytest`。