from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi.testclient import TestClient

from app.core.exceptions import NotFoundError
from app.db.models import FinalVerdict, TaskStatus
from app.db.schemas import (
    AnalysisReportSummary,
    TaskArtifactsRead,
    TaskDetailRead,
    TaskListRead,
    TaskMetricsSummary,
    TaskReportContentSummary,
    TaskReportRead,
)
from app.db.session import get_db_session
from app.main import app


def _task_detail(task_id: uuid.UUID) -> TaskDetailRead:
    return TaskDetailRead(
        id=task_id,
        task_name="task",
        test_type="storage",
        target_host="127.0.0.1",
        status=TaskStatus.pending,
        priority=0,
        retry_count=0,
        scenario_json={},
        final_result_json={},
        final_verdict=FinalVerdict.unknown,
        created_at=datetime.now(UTC),
        started_at=None,
        finished_at=None,
        steps=[],
        metrics_summary=TaskMetricsSummary(total_count=0),
        analysis_report_summary=AnalysisReportSummary(total_reports=0),
        report_paths={},
        analysis_reports=[],
    )


def test_api_smoke(monkeypatch) -> None:
    task_id = uuid.uuid4()
    def override_db():
        yield object()

    app.dependency_overrides[get_db_session] = override_db
    monkeypatch.setattr("app.api.routes_tasks.enqueue_task_run", lambda task_id: None)
    monkeypatch.setattr(
        "app.services.task_service.TaskService.create_task",
        lambda self, payload: type("CreatedTask", (), {"id": task_id})(),
    )
    monkeypatch.setattr(
        "app.services.task_service.TaskService.get_task_or_404",
        lambda self, _task_id: _task_detail(task_id),
    )
    monkeypatch.setattr(
        "app.services.task_service.TaskService.list_tasks",
        lambda self, **kwargs: TaskListRead(items=[], page=1, page_size=20, total=0),
    )
    monkeypatch.setattr(
        "app.services.task_service.TaskService.get_task_report_or_404",
        lambda self, _task_id: TaskReportRead(
            task_id=task_id,
            status=TaskStatus.done,
            final_verdict=FinalVerdict.pass_,
            final_result_json={},
            report_paths={"markdown_path": "report.md"},
            content_summary=TaskReportContentSummary(
                markdown_preview="preview",
                html_preview="<html>",
                json_summary={},
            ),
            analysis_reports=[],
        ),
    )
    monkeypatch.setattr(
        "app.services.task_service.TaskService.get_task_artifacts_or_404",
        lambda self, _task_id: TaskArtifactsRead(task_id=task_id, artifact_dir="/tmp", files=[]),
    )

    client = TestClient(app)
    live = client.get("/health/live")
    create = client.post(
        "/api/tasks",
        json={"task_name": "task", "test_type": "storage", "target_host": "127.0.0.1", "scenario": {}},
    )
    listing = client.get("/api/tasks")
    detail = client.get(f"/api/tasks/{task_id}")
    report = client.get(f"/api/tasks/{task_id}/report")
    artifacts = client.get(f"/api/tasks/{task_id}/artifacts")

    assert live.status_code == 200
    assert create.status_code == 201
    assert listing.status_code == 200
    assert detail.status_code == 200
    assert report.status_code == 200
    assert artifacts.status_code == 200
    assert "X-Request-ID" in detail.headers

    app.dependency_overrides.clear()


def test_api_error_shape(monkeypatch) -> None:
    task_id = uuid.uuid4()
    def override_db():
        yield object()

    app.dependency_overrides[get_db_session] = override_db
    monkeypatch.setattr(
        "app.services.task_service.TaskService.get_task_or_404",
        lambda self, _task_id: (_ for _ in ()).throw(NotFoundError("Task not found")),
    )
    client = TestClient(app)

    response = client.get(f"/api/tasks/{task_id}")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
    assert response.json()["error"]["request_id"]
    app.dependency_overrides.clear()
