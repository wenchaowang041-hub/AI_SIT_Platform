from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.db.models import FinalVerdict, StepStatus, TaskStatus


class TaskCreate(BaseModel):
    task_name: str
    test_type: str
    target_host: str
    priority: int = 0
    scenario: dict = Field(default_factory=dict)


class TaskListItem(BaseModel):
    id: UUID
    task_name: str
    test_type: str
    target_host: str
    status: TaskStatus
    final_verdict: FinalVerdict
    created_at: datetime

    model_config = {"from_attributes": True}


class TaskMetricsSummary(BaseModel):
    total_count: int
    by_source: dict[str, int] = Field(default_factory=dict)
    latest_metric_at: datetime | None = None
    max_temperature_c: float | None = None
    new_sel_event_count: int = 0


class AnalysisReportSummary(BaseModel):
    total_reports: int
    latest_report_id: int | None = None
    latest_verdict: str | None = None
    latest_created_at: datetime | None = None
    latest_rule_engine_version: str | None = None


class TaskArtifactsItem(BaseModel):
    name: str
    path: str
    relative_path: str
    size_bytes: int
    modified_at: float


class TaskArtifactsRead(BaseModel):
    task_id: UUID
    artifact_dir: str
    files: list[TaskArtifactsItem] = Field(default_factory=list)


class TaskReportContentSummary(BaseModel):
    markdown_preview: str
    html_preview: str
    json_summary: dict = Field(default_factory=dict)


class TaskReportRead(BaseModel):
    task_id: UUID
    status: TaskStatus
    final_verdict: FinalVerdict
    final_result_json: dict | None
    report_paths: dict[str, str] = Field(default_factory=dict)
    content_summary: TaskReportContentSummary
    analysis_reports: list["AnalysisReportRead"]


class TaskListRead(BaseModel):
    items: list[TaskListItem]
    page: int
    page_size: int
    total: int


class TaskStepRead(BaseModel):
    id: int
    step_name: str
    step_type: str
    status: StepStatus
    started_at: datetime | None
    finished_at: datetime | None
    raw_log_path: str | None
    result_json: dict | None

    model_config = {"from_attributes": True}


class AnalysisReportRead(BaseModel):
    id: int
    summary_json: dict
    root_cause_json: dict
    anomalies_json: dict
    root_cause_candidates_json: dict
    next_actions_json: dict
    bug_draft_md: str
    model_name: str
    rule_engine_version: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TaskDetailRead(BaseModel):
    id: UUID
    task_name: str
    test_type: str
    target_host: str
    status: TaskStatus
    priority: int
    retry_count: int
    scenario_json: dict
    final_result_json: dict | None
    final_verdict: FinalVerdict
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    steps: list[TaskStepRead] = Field(default_factory=list)
    metrics_summary: TaskMetricsSummary
    analysis_report_summary: AnalysisReportSummary
    report_paths: dict[str, str] = Field(default_factory=dict)
    analysis_reports: list[AnalysisReportRead] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class ReanalyzeResponse(BaseModel):
    task_id: UUID
    queued: bool


TaskReportRead.model_rebuild()
