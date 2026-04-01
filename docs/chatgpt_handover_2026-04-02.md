# AI-SIT Platform 阶段回报与下一步研究交接

## 1. 项目当前定位

这是一个面向 `Kunpeng 920 + openEuler` 环境的 AI-SIT 自动化测试平台 MVP，当前已经完成后端主干、规则分析、报告生成、开发环境闭环和最小 Web 界面。

当前技术栈：

- 后端：Python、FastAPI、Celery、SQLAlchemy、Alembic
- 数据与队列：PostgreSQL / Redis 为正式方案
- 本地调试兜底：SQLite + Celery eager 模式
- 前端：Vue 3、Vite、Element Plus、Vue Router、Axios

## 2. 已完成能力

### 后端能力

- 任务 REST API
  - 创建任务
  - 任务列表
  - 任务详情
  - 报告查询
  - artifact 查询
- Test Orchestrator
  - 状态机包含 `pending/running/collecting/analyzing/done/failed`
- 适配器
  - `fio` 适配器
  - `ipmitool` 适配器
- Collector
  - 异步 IPMI collector
  - 支持 sensor / SEL 汇总
- 分析服务
  - 规则引擎主导 verdict
  - LLM 接口预留并已支持 mock provider
- 报告服务
  - Markdown 报告
  - HTML 报告
  - JSON 摘要
- 工程基础
  - `.env` 加载
  - Alembic 初始化和 migration
  - Dockerfile / docker-compose
  - pytest
  - 统一异常处理
  - request_id / task_id 日志贯穿
  - Celery retry 基础
  - fio timeout / collector stop timeout

### 规则引擎能力

当前规则已实现：

- `SEL` 出现 `correctable ecc` / `corrected ecc` -> `warning`
- `SEL` 出现 `uncorrectable ecc` / `ue` -> `fail`
- 温度超过 warning / critical 阈值 -> `warning` / `fail`
- `fio` 带宽低于 baseline 20% -> `warning`
- `fio` 执行失败 -> `fail`
- `dmesg` 关键字接口已预留
  - `AER`
  - `nvme timeout`
  - `IOMMU fault`

统一输出结构：

- `verdict`
- `anomalies`
- `root_cause_candidates`
- `next_actions`
- `llm_analysis`

### 前端能力

当前已提供最小内部工具风格 Web 页面：

- 任务列表页
- 创建任务页
- 任务详情页
- 报告页

页面已接真实后端 API，可演示：

- 查询任务列表
- 按 `status` / `test_type` 筛选
- 创建测试任务
- 查看任务详情
- 查看报告摘要
- 查看 artifact 列表

## 3. 当前项目结构重点

关键目录：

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
  alembic/
  tests/
frontend/
  src/
    api/
    router/
    types/
    utils/
    views/
docs/
```

关键文件：

- 后端入口：`backend/app/main.py`
- 任务 API：`backend/app/api/routes_tasks.py`
- 状态机编排：`backend/app/services/orchestrator.py`
- 分析服务：`backend/app/services/analysis_service.py`
- 规则引擎：`backend/app/services/rule_engine.py`
- LLM 抽象：`backend/app/services/llm_analysis.py`
- 报告服务：`backend/app/services/report_service.py`
- 前端入口：`frontend/src/main.ts`
- 前端任务列表：`frontend/src/views/TaskListView.vue`
- 前端任务详情：`frontend/src/views/TaskDetailView.vue`

## 4. 当前已验证状态

### 已验证通过

- Python 3.11 虚拟环境下后端依赖可安装
- `pytest backend/tests -q` 通过
- Alembic 可在本机 SQLite 上执行
- FastAPI 可本机启动
- Vite 前端可本机启动
- 前端代理到后端 API 可用
- 可通过前端创建任务、查看任务、查看 artifacts
- 报告页和详情页可正常读取后端数据结构

### 本机调试模式

为了让 Windows 本机快速调试，已经增加以下本地兜底配置：

- `DATABASE_URL=sqlite:///.../backend/dev.db`
- `CELERY_BROKER_URL=memory://`
- `CELERY_RESULT_BACKEND=cache+memory://`
- `CELERY_TASK_ALWAYS_EAGER=true`

这意味着：

- 本机不依赖 PostgreSQL
- 本机不依赖 Redis
- 本机不依赖独立 Celery Worker
- API 创建任务后会直接同步触发执行逻辑，便于联调

## 5. 当前真实限制

### 环境限制

当前 Windows 调试机没有：

- `fio`
- `ipmitool`

因此现阶段本机创建任务后，通常会进入：

- `status=failed`
- `final_verdict=fail`

这不是前端或任务链路错误，而是执行器命令在本机不可用导致的预期结果。

### 功能限制

- 没有真正的 Linux / openEuler 实机执行验证
- 没有真实 BMC / IPMI 数据采集联调
- 没有 dmesg collector
- 没有 artifact 下载接口
- 没有更强的报告导出格式
- 没有正式的前端鉴权或多用户能力
- 前端未引入状态管理和更细粒度组件拆分，当前仍偏 MVP

## 6. 当前适合推进的下一步方向

建议 ChatGPT 帮忙评估和设计下一阶段优先级，优先考虑以下几个方向：

### 方向 A：让演示结果更完整

目标：在非 openEuler / 非实机环境下也能演示“成功任务”。

建议项：

- 增加 `mock adapter` 模式
- 增加 `scenario.mock_result` 或配置开关
- 让 `fio` / `ipmitool` 在本地可返回伪造成功结果
- 让前端页面能看到 `done/pass/warning/fail` 的完整示例

### 方向 B：补采集器与证据链

目标：增强异常定位可信度。

建议项：

- 增加 `dmesg` collector
- 新增 AER / NVMe timeout / IOMMU fault 规则
- 结构化采集 `journalctl` / `dmesg`
- 把证据片段纳入 `analysis_report` 和 HTML 报告

### 方向 C：靠近真实 openEuler 部署

目标：从本地开发转向 ARM64 / openEuler 可用。

建议项：

- 在 openEuler ARM64 主机实测 `fio` / `ipmitool`
- 校验 Docker 镜像或直接本机部署脚本
- 校验 shell / 路径 / 权限差异
- 增加 openEuler 上的 bootstrap 文档和问题排查说明

### 方向 D：提升前端可用性

目标：让内部使用更顺手。

建议项：

- artifacts 下载
- 报告页原文查看
- 任务自动轮询刷新
- 失败原因高亮
- 基于状态/结论的快捷筛选
- 组件拆分：状态标签、报告卡片、artifact 表格

## 7. 希望 ChatGPT 重点研究的问题

可以直接把下面这些问题交给 ChatGPT：

1. 基于当前 MVP 结构，第二阶段应该优先做 `mock execution`、`dmesg collector`、`artifact download`、还是 `openEuler 实机适配`？
2. 如何设计一个兼容真实执行和本地演示的 adapter/mock 机制，尽量不污染现有 orchestrator？
3. 规则引擎下一步应如何扩展，才能支持更多硬件异常模式，同时保持可测试性和可解释性？
4. 当前前端是否需要保持轻量页面模式，还是应该开始拆分组件与引入状态管理？
5. 如果目标是在 Kunpeng 920 + openEuler 上做 SIT 平台，最关键的工程化缺口有哪些？

## 8. 当前运行方式

后端：

```bash
E:\72785\Codex\AI重点工作\.venv311\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir backend
```

前端：

```bash
cd frontend
npm install
npm run dev
```

访问地址：

- 前端：`http://127.0.0.1:5173`
- 后端：`http://127.0.0.1:8000`
- Swagger：`http://127.0.0.1:8000/docs`

## 9. 结论

当前项目已经不再是纯骨架，而是具备以下闭环：

- 后端 API 可运行
- 数据库迁移可执行
- 任务可创建
- 状态机可执行
- artifacts 可落盘
- 规则分析可输出
- 报告可生成
- Web 页面可演示

下一步最值得做的，不是再堆更多页面，而是补“可成功演示的执行路径”和“更强的真实证据采集能力”。
