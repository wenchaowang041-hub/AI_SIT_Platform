from __future__ import annotations

import enum
import uuid
from datetime import UTC, datetime

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

json_type = JSON().with_variant(JSONB, "postgresql")


def utc_now() -> datetime:
    return datetime.now(UTC)


class TaskStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    collecting = "collecting"
    analyzing = "analyzing"
    done = "done"
    failed = "failed"


class FinalVerdict(str, enum.Enum):
    pass_ = "pass"
    fail = "fail"
    warning = "warning"
    unknown = "unknown"


class StepStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    done = "done"
    failed = "failed"


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_name: Mapped[str] = mapped_column(String(255), nullable=False)
    test_type: Mapped[str] = mapped_column(String(64), nullable=False)
    target_host: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[TaskStatus] = mapped_column(
        Enum(TaskStatus, name="task_status"),
        default=TaskStatus.pending,
        nullable=False,
    )
    priority: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    scenario_json: Mapped[dict] = mapped_column(json_type, default=dict, nullable=False)
    final_result_json: Mapped[dict | None] = mapped_column(json_type, nullable=True)
    final_verdict: Mapped[FinalVerdict] = mapped_column(
        Enum(FinalVerdict, name="final_verdict"),
        default=FinalVerdict.unknown,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    steps: Mapped[list["TaskStep"]] = relationship(back_populates="task", cascade="all, delete-orphan")
    metrics: Mapped[list["CollectedMetric"]] = relationship(
        back_populates="task",
        cascade="all, delete-orphan",
    )
    analysis_reports: Mapped[list["AnalysisReport"]] = relationship(
        back_populates="task",
        cascade="all, delete-orphan",
    )


class TaskStep(Base):
    __tablename__ = "task_steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("tasks.id"), nullable=False)
    step_name: Mapped[str] = mapped_column(String(128), nullable=False)
    step_type: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[StepStatus] = mapped_column(
        Enum(StepStatus, name="step_status"),
        default=StepStatus.pending,
        nullable=False,
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    raw_log_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    result_json: Mapped[dict | None] = mapped_column(json_type, nullable=True)

    task: Mapped[Task] = relationship(back_populates="steps")


class CollectedMetric(Base):
    __tablename__ = "collected_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("tasks.id"), nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    payload_json: Mapped[dict] = mapped_column(json_type, default=dict, nullable=False)

    task: Mapped[Task] = relationship(back_populates="metrics")


class AnalysisReport(Base):
    __tablename__ = "analysis_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("tasks.id"), nullable=False)
    summary_json: Mapped[dict] = mapped_column(json_type, default=dict, nullable=False)
    root_cause_json: Mapped[dict] = mapped_column(json_type, default=dict, nullable=False)
    anomalies_json: Mapped[dict] = mapped_column(json_type, default=dict, nullable=False)
    root_cause_candidates_json: Mapped[dict] = mapped_column(json_type, default=dict, nullable=False)
    next_actions_json: Mapped[dict] = mapped_column(json_type, default=dict, nullable=False)
    bug_draft_md: Mapped[str] = mapped_column(Text, default="", nullable=False)
    model_name: Mapped[str] = mapped_column(String(128), default="rule-engine", nullable=False)
    rule_engine_version: Mapped[str] = mapped_column(String(64), default="rule-engine.v1", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    task: Mapped[Task] = relationship(back_populates="analysis_reports")
