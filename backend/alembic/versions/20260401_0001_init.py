"""initial schema

Revision ID: 20260401_0001
Revises:
Create Date: 2026-04-01 00:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20260401_0001"
down_revision: str | None = None
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

task_status_enum = sa.Enum(
    "pending",
    "running",
    "collecting",
    "analyzing",
    "done",
    "failed",
    name="task_status",
)
final_verdict_enum = sa.Enum(
    "pass",
    "fail",
    "warning",
    "unknown",
    name="final_verdict",
)
step_status_enum = sa.Enum(
    "pending",
    "running",
    "done",
    "failed",
    name="step_status",
)

json_type = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")
uuid_type = sa.Uuid()


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        task_status_enum.create(bind, checkfirst=True)
        final_verdict_enum.create(bind, checkfirst=True)
        step_status_enum.create(bind, checkfirst=True)

    op.create_table(
        "tasks",
        sa.Column("id", uuid_type, primary_key=True, nullable=False),
        sa.Column("task_name", sa.String(length=255), nullable=False),
        sa.Column("test_type", sa.String(length=64), nullable=False),
        sa.Column("target_host", sa.String(length=255), nullable=False),
        sa.Column("status", task_status_enum, nullable=False, server_default="pending"),
        sa.Column("priority", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("scenario_json", json_type, nullable=False),
        sa.Column("final_result_json", json_type, nullable=True),
        sa.Column("final_verdict", final_verdict_enum, nullable=False, server_default="unknown"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "task_steps",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
        sa.Column("task_id", uuid_type, sa.ForeignKey("tasks.id"), nullable=False),
        sa.Column("step_name", sa.String(length=128), nullable=False),
        sa.Column("step_type", sa.String(length=64), nullable=False),
        sa.Column("status", step_status_enum, nullable=False, server_default="pending"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("raw_log_path", sa.Text(), nullable=True),
        sa.Column("result_json", json_type, nullable=True),
    )

    op.create_table(
        "collected_metrics",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
        sa.Column("task_id", uuid_type, sa.ForeignKey("tasks.id"), nullable=False),
        sa.Column("source", sa.String(length=64), nullable=False),
        sa.Column("ts", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("payload_json", json_type, nullable=False),
    )

    op.create_table(
        "analysis_reports",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
        sa.Column("task_id", uuid_type, sa.ForeignKey("tasks.id"), nullable=False),
        sa.Column("summary_json", json_type, nullable=False),
        sa.Column("root_cause_json", json_type, nullable=False),
        sa.Column("bug_draft_md", sa.Text(), nullable=False, server_default=""),
        sa.Column("model_name", sa.String(length=128), nullable=False, server_default="rule-engine"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )


def downgrade() -> None:
    op.drop_table("analysis_reports")
    op.drop_table("collected_metrics")
    op.drop_table("task_steps")
    op.drop_table("tasks")

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        step_status_enum.drop(bind, checkfirst=True)
        final_verdict_enum.drop(bind, checkfirst=True)
        task_status_enum.drop(bind, checkfirst=True)
