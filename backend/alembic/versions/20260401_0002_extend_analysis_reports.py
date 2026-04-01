"""extend analysis reports

Revision ID: 20260401_0002
Revises: 20260401_0001
Create Date: 2026-04-01 00:30:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20260401_0002"
down_revision: str | None = "20260401_0001"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

json_type = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    op.add_column(
        "analysis_reports",
        sa.Column("anomalies_json", json_type, nullable=False, server_default=sa.text("'{}'")),
    )
    op.add_column(
        "analysis_reports",
        sa.Column("root_cause_candidates_json", json_type, nullable=False, server_default=sa.text("'{}'")),
    )
    op.add_column(
        "analysis_reports",
        sa.Column("next_actions_json", json_type, nullable=False, server_default=sa.text("'{}'")),
    )
    op.add_column(
        "analysis_reports",
        sa.Column("rule_engine_version", sa.String(length=64), nullable=False, server_default="rule-engine.v1"),
    )


def downgrade() -> None:
    op.drop_column("analysis_reports", "rule_engine_version")
    op.drop_column("analysis_reports", "next_actions_json")
    op.drop_column("analysis_reports", "root_cause_candidates_json")
    op.drop_column("analysis_reports", "anomalies_json")
