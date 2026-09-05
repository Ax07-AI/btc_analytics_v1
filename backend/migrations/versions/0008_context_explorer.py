"""add saved analysis definitions and explorer metadata

Revision ID: 0008_context_explorer
Revises: 0007_forward_analysis
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0008_context_explorer"
down_revision: str | None = "0007_forward_analysis"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    json_type = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")

    op.add_column(
        "analysis_runs",
        sa.Column(
            "anchor_provenance_filter",
            sa.String(length=24),
            nullable=False,
            server_default="all",
        ),
    )
    op.add_column(
        "analysis_runs",
        sa.Column("saved_definition_key", sa.String(length=36), nullable=True),
    )
    op.add_column(
        "analysis_runs",
        sa.Column("saved_definition_revision", sa.Integer(), nullable=True),
    )
    op.create_index(
        "ix_analysis_runs_saved_definition",
        "analysis_runs",
        ["saved_definition_key", "created_at"],
    )

    op.create_table(
        "analysis_definitions",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("definition_key", sa.String(length=36), nullable=False, unique=True),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column("query_kind", sa.String(length=24), nullable=False),
        sa.Column("timeframe", sa.String(length=8), nullable=False),
        sa.Column("current_revision", sa.Integer(), nullable=False),
        sa.Column("is_archived", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("parent_definition_key", sa.String(length=36), nullable=True),
        sa.Column("parent_revision", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index(
        "ix_analysis_definitions_lookup",
        "analysis_definitions",
        ["symbol", "is_archived", "updated_at"],
    )

    op.create_table(
        "analysis_definition_revisions",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("definition_key", sa.String(length=36), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column("query_kind", sa.String(length=24), nullable=False),
        sa.Column("timeframe", sa.String(length=8), nullable=False),
        sa.Column("definition", json_type, nullable=False),
        sa.Column("horizons", json_type, nullable=False),
        sa.Column("thresholds", json_type, nullable=False),
        sa.Column("anchor_provenance_filter", sa.String(length=24), nullable=False),
        sa.Column("indicator_registry_version", sa.String(length=32), nullable=False),
        sa.Column("event_registry_version", sa.String(length=32), nullable=False),
        sa.Column("pattern_registry_version", sa.String(length=32), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.UniqueConstraint(
            "definition_key",
            "revision",
            name="uq_analysis_definition_revision",
        ),
    )
    op.create_index(
        "ix_analysis_definition_revisions_lookup",
        "analysis_definition_revisions",
        ["definition_key", "revision"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_analysis_definition_revisions_lookup",
        table_name="analysis_definition_revisions",
    )
    op.drop_table("analysis_definition_revisions")
    op.drop_index("ix_analysis_definitions_lookup", table_name="analysis_definitions")
    op.drop_table("analysis_definitions")
    op.drop_index("ix_analysis_runs_saved_definition", table_name="analysis_runs")
    op.drop_column("analysis_runs", "saved_definition_revision")
    op.drop_column("analysis_runs", "saved_definition_key")
    op.drop_column("analysis_runs", "anchor_provenance_filter")
