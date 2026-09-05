"""add pattern calibration diagnostics

Revision ID: 0010_pattern_calibration
Revises: 0009_zigzag
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")

revision: str = "0010_pattern_calibration"
down_revision: str | None = "0009_zigzag"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "pattern_calibration_runs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("timeframe", sa.String(length=8), nullable=False),
        sa.Column("calibration_version", sa.String(length=32), nullable=False),
        sa.Column("pattern_registry_version", sa.String(length=32), nullable=False),
        sa.Column("zigzag_registry_version", sa.String(length=32), nullable=False),
        sa.Column("p5_candidates", sa.Integer(), nullable=False),
        sa.Column("p5_accepted", sa.Integer(), nullable=False),
        sa.Column("zigzag_candidates", sa.Integer(), nullable=False),
        sa.Column("zigzag_accepted", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.UniqueConstraint(
            "source",
            "symbol",
            "timeframe",
            "calibration_version",
            name="uq_pattern_calibration_snapshot",
        ),
    )
    op.create_index(
        "ix_pattern_calibration_runs_lookup",
        "pattern_calibration_runs",
        ["symbol", "timeframe", "calibration_version"],
    )

    op.create_table(
        "pattern_candidate_diagnostics",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("timeframe", sa.String(length=8), nullable=False),
        sa.Column("calibration_version", sa.String(length=32), nullable=False),
        sa.Column("candidate_key", sa.String(length=32), nullable=False),
        sa.Column("pivot_source", sa.String(length=32), nullable=False),
        sa.Column("candidate_family", sa.String(length=32), nullable=False),
        sa.Column("pattern_type", sa.String(length=64), nullable=False),
        sa.Column("accepted", sa.Boolean(), nullable=False),
        sa.Column("pattern_key", sa.String(length=32), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("rejection_reasons", JSON_TYPE, nullable=False),
        sa.Column("diagnostic_flags", JSON_TYPE, nullable=False),
        sa.Column("metrics", JSON_TYPE, nullable=False),
        sa.Column("points", JSON_TYPE, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.UniqueConstraint(
            "source",
            "symbol",
            "timeframe",
            "calibration_version",
            "candidate_key",
            name="uq_pattern_candidate_diagnostic",
        ),
    )
    op.create_index(
        "ix_pattern_candidate_diagnostics_lookup",
        "pattern_candidate_diagnostics",
        ["symbol", "timeframe", "calibration_version", "pivot_source", "detected_at"],
    )
    op.create_index(
        "ix_pattern_candidate_diagnostics_pattern",
        "pattern_candidate_diagnostics",
        ["symbol", "timeframe", "pattern_type", "accepted", "detected_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_pattern_candidate_diagnostics_pattern",
        table_name="pattern_candidate_diagnostics",
    )
    op.drop_index(
        "ix_pattern_candidate_diagnostics_lookup",
        table_name="pattern_candidate_diagnostics",
    )
    op.drop_table("pattern_candidate_diagnostics")
    op.drop_index(
        "ix_pattern_calibration_runs_lookup",
        table_name="pattern_calibration_runs",
    )
    op.drop_table("pattern_calibration_runs")
