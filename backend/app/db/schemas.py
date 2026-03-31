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
    bug_draft_md: str
    model_name: str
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
    analysis_reports: list[AnalysisReportRead] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class TaskReportRead(BaseModel):
    task_id: UUID
    status: TaskStatus
    final_verdict: FinalVerdict
    final_result_json: dict | None
    analysis_reports: list[AnalysisReportRead]


class ReanalyzeResponse(BaseModel):
    task_id: UUID
    queued: bool
