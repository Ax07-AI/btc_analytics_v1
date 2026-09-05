"""add forward analysis run metadata

Revision ID: 0007_forward_analysis
Revises: 0006_chart_patterns
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0007_forward_analysis"
down_revision: str | None = "0006_chart_patterns"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    json_type = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
    op.create_table(
        "analysis_runs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("run_key", sa.String(length=36), nullable=False, unique=True),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("timeframe", sa.String(length=8), nullable=False),
        sa.Column("engine_version", sa.String(length=32), nullable=False),
        sa.Column("query_kind", sa.String(length=24), nullable=False),
        sa.Column("definition", json_type, nullable=False),
        sa.Column("horizons", json_type, nullable=False),
        sa.Column("thresholds", json_type, nullable=False),
        sa.Column("indicator_registry_version", sa.String(length=32), nullable=False),
        sa.Column("event_registry_version", sa.String(length=32), nullable=False),
        sa.Column("pattern_registry_version", sa.String(length=32), nullable=False),
        sa.Column("anchor_count", sa.Integer(), nullable=False),
        sa.Column("summary", json_type, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index(
        "ix_analysis_runs_lookup",
        "analysis_runs",
        ["symbol", "timeframe", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_analysis_runs_lookup", table_name="analysis_runs")
    op.drop_table("analysis_runs")
