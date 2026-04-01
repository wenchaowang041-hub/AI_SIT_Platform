from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import NotFoundError, ValidationAppError
from app.db.models import AnalysisReport, CollectedMetric, FinalVerdict, Task, TaskStatus
from app.db.schemas import (
    AnalysisReportSummary,
    TaskArtifactsRead,
    TaskCreate,
    TaskDetailRead,
    TaskListItem,
    TaskListRead,
    TaskMetricsSummary,
    TaskReportContentSummary,
    TaskReportRead,
)
from app.services.artifact_service import ArtifactService
from app.services.report_service import ReportService


class TaskService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.artifact_service = ArtifactService()
        self.report_service = ReportService(self.artifact_service)

    def create_task(self, payload: TaskCreate) -> Task:
        task = Task(
            task_name=payload.task_name,
            test_type=payload.test_type,
            target_host=payload.target_host,
            priority=payload.priority,
            scenario_json=payload.scenario,
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def list_tasks(
        self,
        page: int = 1,
        page_size: int = 20,
        status_value: str | None = None,
        test_type: str | None = None,
        final_verdict: str | None = None,
        created_from: datetime | None = None,
        created_to: datetime | None = None,
    ) -> TaskListRead:
        filters = []
        try:
            if status_value:
                filters.append(Task.status == TaskStatus(status_value))
            if final_verdict:
                filters.append(Task.final_verdict == FinalVerdict(final_verdict))
        except ValueError as exc:
            raise ValidationAppError(str(exc)) from exc

        if test_type:
            filters.append(Task.test_type == test_type)
        if created_from:
            filters.append(Task.created_at >= created_from)
        if created_to:
            filters.append(Task.created_at <= created_to)

        total = self.db.execute(select(func.count()).select_from(Task).where(*filters)).scalar_one()
        query = (
            select(Task)
            .where(*filters)
            .order_by(Task.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        tasks = self.db.execute(query).scalars().all()
        return TaskListRead(
            items=[TaskListItem.model_validate(task) for task in tasks],
            page=page,
            page_size=page_size,
            total=total,
        )

    def get_task_or_404(self, task_id: UUID) -> TaskDetailRead:
        task = self._load_task(task_id)
        metrics_summary = self._build_metrics_summary(task.metrics)
        analysis_report_summary = self._build_analysis_report_summary(task.analysis_reports)
        report_paths = (task.final_result_json or {}).get("report_paths", {})
        return TaskDetailRead(
            id=task.id,
            task_name=task.task_name,
            test_type=task.test_type,
            target_host=task.target_host,
            status=task.status,
            priority=task.priority,
            retry_count=task.retry_count,
            scenario_json=task.scenario_json,
            final_result_json=task.final_result_json,
            final_verdict=task.final_verdict,
            created_at=task.created_at,
            started_at=task.started_at,
            finished_at=task.finished_at,
            steps=[step for step in task.steps],
            metrics_summary=metrics_summary,
            analysis_report_summary=analysis_report_summary,
            report_paths=report_paths,
            analysis_reports=[report for report in task.analysis_reports],
        )

    def get_task_report_or_404(self, task_id: UUID) -> TaskReportRead:
        task = self._load_task(task_id)
        report_paths = (task.final_result_json or {}).get("report_paths", {})
        report_summary = self.report_service.load_report_summary(report_paths) if report_paths else {
            "paths": {},
            "content_summary": {
                "markdown_preview": "",
                "html_preview": "",
                "json_summary": {},
            },
        }
        return TaskReportRead(
            task_id=task.id,
            status=task.status,
            final_verdict=task.final_verdict,
            final_result_json=task.final_result_json,
            report_paths=report_summary["paths"],
            content_summary=TaskReportContentSummary(**report_summary["content_summary"]),
            analysis_reports=[report for report in task.analysis_reports],
        )

    def get_task_artifacts_or_404(self, task_id: UUID) -> TaskArtifactsRead:
        self._load_task(task_id)
        artifact_dir = str(self.artifact_service.ensure_task_dir(task_id))
        return TaskArtifactsRead(
            task_id=task_id,
            artifact_dir=artifact_dir,
            files=self.artifact_service.list_task_artifacts(task_id),
        )

    def ensure_task_exists(self, task_id: UUID) -> None:
        self._load_task(task_id)

    def _load_task(self, task_id: UUID) -> Task:
        self.db.expire_all()
        query = (
            select(Task)
            .options(
                selectinload(Task.steps),
                selectinload(Task.analysis_reports),
                selectinload(Task.metrics),
            )
            .where(Task.id == task_id)
        )
        task = self.db.execute(query).scalar_one_or_none()
        if task is None:
            raise NotFoundError("Task not found")
        return task

    @staticmethod
    def _build_metrics_summary(metrics: list[CollectedMetric]) -> TaskMetricsSummary:
        by_source: dict[str, int] = {}
        latest_metric_at = None
        max_temperature_c = None
        new_sel_event_count = 0

        for metric in metrics:
            by_source[metric.source] = by_source.get(metric.source, 0) + 1
            if latest_metric_at is None or metric.ts > latest_metric_at:
                latest_metric_at = metric.ts
            payload = metric.payload_json or {}
            if metric.source == "ipmi_sensor":
                temperature = payload.get("temperature_c")
                if temperature is not None:
                    max_temperature_c = temperature if max_temperature_c is None else max(max_temperature_c, temperature)
            if metric.source == "ipmi_sel" and payload.get("is_new"):
                new_sel_event_count += 1

        return TaskMetricsSummary(
            total_count=len(metrics),
            by_source=by_source,
            latest_metric_at=latest_metric_at,
            max_temperature_c=max_temperature_c,
            new_sel_event_count=new_sel_event_count,
        )

    @staticmethod
    def _build_analysis_report_summary(reports: list[AnalysisReport]) -> AnalysisReportSummary:
        if not reports:
            return AnalysisReportSummary(total_reports=0)
        latest_report = max(reports, key=lambda report: report.created_at)
        return AnalysisReportSummary(
            total_reports=len(reports),
            latest_report_id=latest_report.id,
            latest_verdict=latest_report.summary_json.get("verdict"),
            latest_created_at=latest_report.created_at,
            latest_rule_engine_version=latest_report.rule_engine_version,
        )
