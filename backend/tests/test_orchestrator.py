from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from pathlib import Path

from app.db.models import FinalVerdict, TaskStatus
from app.services.orchestrator import TaskOrchestrator


@dataclass
class FakeTask:
    id: uuid.UUID
    task_name: str = "fio-task"
    test_type: str = "storage"
    target_host: str = "127.0.0.1"
    status: TaskStatus = TaskStatus.pending
    scenario_json: dict = field(default_factory=lambda: {"fio": {"runtime": 1}})
    final_result_json: dict | None = None
    final_verdict: FinalVerdict = FinalVerdict.unknown
    started_at: object | None = None
    finished_at: object | None = None


class FakeSession:
    def __init__(self, task: FakeTask) -> None:
        self.task = task
        self.added: list[object] = []

    def get(self, _model, _task_id):  # noqa: ANN001
        return self.task

    def commit(self) -> None:
        return None

    def refresh(self, _item) -> None:  # noqa: ANN001
        return None

    def add(self, item) -> None:  # noqa: ANN001
        self.added.append(item)


def test_orchestrator_happy_path(monkeypatch, tmp_path) -> None:
    task = FakeTask(id=uuid.uuid4())
    session = FakeSession(task)
    orchestrator = TaskOrchestrator(session)  # type: ignore[arg-type]
    steps: list[tuple[str, str]] = []

    async def fake_start(self) -> None:  # noqa: ANN001
        return None

    async def fake_stop(self) -> None:  # noqa: ANN001
        return None

    monkeypatch.setattr(
        orchestrator.fio_adapter,
        "execute",
        lambda _config: {
            "adapter": "fio",
            "status": "success",
            "raw_log_path": str(Path(tmp_path) / "fio.log"),
            "result": {"read_bw_mib": 100},
            "errors": [],
            "timed_out": False,
        },
    )
    monkeypatch.setattr("app.collectors.ipmi_collector.IpmiCollector.start", fake_start)
    monkeypatch.setattr("app.collectors.ipmi_collector.IpmiCollector.stop", fake_stop)
    monkeypatch.setattr(
        "app.collectors.ipmi_collector.IpmiCollector.summary",
        lambda self: {"sensor_samples": [], "sel_events": [], "new_sel_events": [], "max_temperature_c": 60},
    )
    monkeypatch.setattr(orchestrator, "_upsert_step", lambda *args: steps.append(("upsert", args[1])))
    monkeypatch.setattr(orchestrator, "_complete_step", lambda *args: steps.append(("complete", args[1])))
    monkeypatch.setattr(orchestrator, "_persist_collector_metrics", lambda *args: None)
    monkeypatch.setattr(orchestrator, "_save_analysis_report", lambda *args: None)
    monkeypatch.setattr(
        orchestrator.report_service,
        "generate",
        lambda **kwargs: {"markdown_path": "report.md", "html_path": "report.html", "json_path": "report.json"},
    )

    result = orchestrator.run(task.id)

    assert result["analysis_result"]["verdict"] == "pass"
    assert task.status == TaskStatus.done
    assert task.final_verdict == FinalVerdict.pass_
    assert ("upsert", "fio_run") in steps
    assert ("complete", "fio_run") in steps
