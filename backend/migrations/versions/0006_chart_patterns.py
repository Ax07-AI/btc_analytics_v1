"""add causal pivots and chart patterns

Revision ID: 0006_chart_patterns
Revises: 0005_indicators_events
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0006_chart_patterns"
down_revision = "0005_indicators_events"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "price_pivots",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("source", sa.String(32), nullable=False),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(8), nullable=False),
        sa.Column("registry_version", sa.String(32), nullable=False),
        sa.Column("kind", sa.String(8), nullable=False),
        sa.Column("pivot_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("price", sa.Numeric(38, 18), nullable=False),
        sa.Column("candle_provenance", sa.String(32), nullable=False),
        sa.Column("candle_index", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "source",
            "symbol",
            "timeframe",
            "pivot_time",
            "kind",
            "registry_version",
            name="uq_price_pivot_identity",
        ),
    )
    op.create_index(
        "ix_price_pivots_lookup",
        "price_pivots",
        ["symbol", "timeframe", "registry_version", "pivot_time"],
    )

    op.create_table(
        "chart_patterns",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("source", sa.String(32), nullable=False),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(8), nullable=False),
        sa.Column("registry_version", sa.String(32), nullable=False),
        sa.Column("pattern_key", sa.String(32), nullable=False),
        sa.Column("pattern_type", sa.String(64), nullable=False),
        sa.Column("family", sa.String(32), nullable=False),
        sa.Column("direction", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("failed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("invalidated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("breakout_level", sa.Numeric(38, 18), nullable=True),
        sa.Column("candle_provenance", sa.String(32), nullable=False),
        sa.Column("points", JSON_TYPE, nullable=False),
        sa.Column("segments", JSON_TYPE, nullable=False),
        sa.Column("metadata", JSON_TYPE, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "source",
            "symbol",
            "timeframe",
            "pattern_key",
            "registry_version",
            name="uq_chart_pattern_identity",
        ),
    )
    op.create_index(
        "ix_chart_patterns_lookup",
        "chart_patterns",
        ["symbol", "timeframe", "registry_version", "detected_at"],
    )
    op.create_index(
        "ix_chart_patterns_type_status",
        "chart_patterns",
        ["symbol", "timeframe", "pattern_type", "status", "detected_at"],
    )

    op.create_table(
        "pattern_transitions",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("source", sa.String(32), nullable=False),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(8), nullable=False),
        sa.Column("registry_version", sa.String(32), nullable=False),
        sa.Column("pattern_key", sa.String(32), nullable=False),
        sa.Column("pattern_type", sa.String(64), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("candle_provenance", sa.String(32), nullable=False),
        sa.Column("payload", JSON_TYPE, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "source",
            "symbol",
            "timeframe",
            "pattern_key",
            "registry_version",
            "status",
            "occurred_at",
            name="uq_pattern_transition_identity",
        ),
    )
    op.create_index(
        "ix_pattern_transitions_lookup",
        "pattern_transitions",
        ["symbol", "timeframe", "registry_version", "occurred_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_pattern_transitions_lookup", table_name="pattern_transitions")
    op.drop_table("pattern_transitions")
    op.drop_index("ix_chart_patterns_type_status", table_name="chart_patterns")
    op.drop_index("ix_chart_patterns_lookup", table_name="chart_patterns")
    op.drop_table("chart_patterns")
    op.drop_index("ix_price_pivots_lookup", table_name="price_pivots")
    op.drop_table("price_pivots")
