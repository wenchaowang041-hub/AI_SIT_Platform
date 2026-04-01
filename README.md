# AI-SIT Platform MVP

面向 `Kunpeng 920 + openEuler` 环境的 AI-SIT 自动化测试平台后端 MVP。

当前版本重点是把本地开发环境跑通，提供最小可运行闭环：

- FastAPI API 服务
- Celery Worker
- PostgreSQL
- Redis
- Vue3 + Vite + Element Plus Web 界面
- Alembic 数据库迁移
- `fio` / `ipmitool` 适配器
- 异步 IPMI collector
- 本地 artifacts 落盘

## 目录结构

```text
backend/
  alembic/
  app/
  artifacts/
  alembic.ini
  Dockerfile
  requirements.txt
frontend/
  src/
  index.html
  package.json
  vite.config.ts
scripts/
  bootstrap_openEuler.sh
  dev_start.sh
  run_worker.sh
docker-compose.yml
.env.example
README.md
```

## 环境变量

项目支持从仓库根目录 `.env` 或 `backend/.env` 加载配置。

可用变量：

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/ai_sit
REDIS_URL=redis://localhost:6379/0
ARTIFACTS_ROOT=backend/artifacts
LOG_LEVEL=INFO
```

初始化本地配置：

```bash
cp .env.example .env
```

## 本地启动

### 1. 准备依赖

推荐 Python 3.11+。

openEuler ARM64 主机可先执行：

```bash
sh scripts/bootstrap_openEuler.sh
```

如果数据库和 Redis 已经由你自己管理，可以直接进入下一步。

### 2. 启动 API

```bash
sh scripts/dev_start.sh
```

该脚本会自动完成：

- 创建 `.venv`
- 安装 `backend/requirements.txt`
- 执行 `alembic upgrade head`
- 启动 FastAPI 开发服务

默认监听：

```text
http://127.0.0.1:8000
```

### 3. 启动 Worker

新开一个终端执行：

```bash
sh scripts/run_worker.sh
```

### 4. 启动 Web 前端

前端基于 `Vue3 + Vite + Element Plus`，默认通过 Vite 代理转发到本地后端 API。

```bash
cd frontend
npm install
npm run dev
```

默认访问：

```text
http://127.0.0.1:5173
```

开发代理配置位于：

```text
frontend/.env.development
frontend/vite.config.ts
```

默认代理目标：

```env
VITE_BACKEND_TARGET=http://127.0.0.1:8000
VITE_API_BASE=/api
```

如需自定义前端联调地址，可参考：

```text
frontend/.env.example
```

## Docker 启动

确保本机已安装 Docker 和 Docker Compose Plugin。

直接在仓库根目录执行：

```bash
docker compose up --build
```

启动内容：

- `api`
- `worker`
- `postgres`
- `redis`

默认端口：

- API: `8000`
- PostgreSQL: `5432`
- Redis: `6379`

停止环境：

```bash
docker compose down
```

如需同时删除数据库卷：

```bash
docker compose down -v
```

## Alembic 使用

### 初始化到最新版本

```bash
cd backend
alembic upgrade head
```

### 查看当前版本

```bash
cd backend
alembic current
```

### 回滚一个版本

```bash
cd backend
alembic downgrade -1
```

首个 migration 已创建，可生成以下表：

- `tasks`
- `task_steps`
- `collected_metrics`
- `analysis_reports`

## 健康检查

### Liveness

```bash
curl http://127.0.0.1:8000/health/live
```

### Readiness

```bash
curl http://127.0.0.1:8000/health/ready
```

`/health/ready` 至少会检查数据库连通性；数据库未就绪时返回 `503`。

## 创建测试任务示例

```bash
curl -X POST http://127.0.0.1:8000/api/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "task_name": "fio_randread_bmc_watch",
    "test_type": "storage",
    "target_host": "192.168.1.10",
    "priority": 1,
    "scenario": {
      "fio": {
        "filename": "/tmp/fio-test.img",
        "rw": "randread",
        "bs": "4k",
        "iodepth": 16,
        "numjobs": 1,
        "runtime": 30
      },
      "collectors": {
        "ipmi_sensor_interval_sec": 10,
        "ipmi_sel_interval_sec": 30
      },
      "baseline_read_bw_mib": 100
    }
  }'
```

查询任务：

```bash
curl http://127.0.0.1:8000/api/tasks
curl http://127.0.0.1:8000/api/tasks/<task_id>
curl http://127.0.0.1:8000/api/tasks/<task_id>/report
```

## Web 页面说明

当前已提供最小可运行前端页面：

- 任务列表页：查看任务、按 `status` / `test_type` 筛选、刷新
- 创建任务页：填写基础参数并提交任务
- 任务详情页：查看任务基础信息、steps、fio 摘要、collector 摘要、analysis 摘要和 artifacts
- 报告页：查看 markdown/html/json 摘要和报告路径

页面路由：

```text
/tasks
/tasks/create
/tasks/:task_id
/tasks/:task_id/report
```

## 说明

- 当前阶段优先保证开发环境可启动，不追求复杂功能。
- API 和 Worker 都通过 Alembic 初始化数据库，不依赖应用启动时自动建表。
- `analysis_service` 和 `report_service` 仍然保留为后续扩展点。
- 原始日志和结构化结果落在 `backend/artifacts/<task_id>/`。
