# AI-SIT Platform MVP

面向 `Kunpeng 920 + openEuler` 场景的 AI-SIT 自动化测试平台第一阶段后端骨架，技术栈为 `Python + FastAPI + Celery + Redis + PostgreSQL`。

## 当前能力

- 提供任务创建、列表、详情、报告、重分析 REST API
- 使用有限状态机驱动 `pending -> running -> collecting -> analyzing -> done/failed`
- 统一封装 shell 执行，避免业务代码直接调用 `subprocess.run`
- 提供 `fio` 和 `ipmitool` 适配器，输出标准化 JSON
- 提供异步 `IpmiCollector`，支持 `SEL` 与 `SDR/Sensor` 采集
- 结果与原始日志写入本地 `backend/artifacts/`
- 预留 `analysis_service` 与 `report_service` 扩展点

## 项目结构

```text
backend/
  app/
    api/
    adapters/
    collectors/
    core/
    db/
    services/
    tasks/
    main.py
  artifacts/
  requirements.txt
README.md
```

## 环境准备

1. 安装 Python 3.11+
2. 启动 PostgreSQL 和 Redis
3. 在目标执行节点安装 `fio` 与 `ipmitool`
4. 推荐在 openEuler ARM64 环境中运行

## 安装依赖

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

## 环境变量

默认配置见 `backend/app/core/config.py`，常用变量如下：

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/ai_sit
REDIS_URL=redis://localhost:6379/0
ARTIFACTS_ROOT=backend/artifacts
LOG_LEVEL=INFO
```

## 启动 API

```bash
uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000 --reload
```

## 启动 Celery Worker

```bash
celery -A app.core.celery_app.celery_app worker --workdir backend --loglevel=info
```

## API 示例

创建任务：

```bash
curl -X POST http://127.0.0.1:8000/api/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "task_name": "fio_randread_bmc_watch",
    "test_type": "storage",
    "target_host": "192.168.1.10",
    "scenario": {
      "fio": {
        "filename": "/dev/nvme0n1",
        "rw": "randread",
        "bs": "4k",
        "iodepth": 64,
        "numjobs": 4,
        "runtime": 60
      },
      "collectors": {
        "ipmi_sensor_interval_sec": 10,
        "ipmi_sel_interval_sec": 30
      },
      "baseline_read_bw_mib": 2000
    }
  }'
```

查询任务：

```bash
curl http://127.0.0.1:8000/api/tasks
curl http://127.0.0.1:8000/api/tasks/<task_id>
curl http://127.0.0.1:8000/api/tasks/<task_id>/report
```

## 说明

- 当前版本为 MVP 骨架，重点是分层、执行链路和扩展点
- `analysis_service` 当前以规则引擎为主，LLM 调用接口已预留
- `report_service` 当前生成 Markdown/JSON 报告，后续可扩展 HTML/PDF
- 原始命令输出与结构化结果均保存在 `backend/artifacts/<task_id>/`
