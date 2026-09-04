"""add canonical indicator snapshots and technical events

Revision ID: 0005_indicators_events
Revises: 0004_candle_provenance
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")

revision: str = "0005_indicators_events"
down_revision: str | None = "0004_candle_provenance"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "indicator_snapshots",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("timeframe", sa.String(length=8), nullable=False),
        sa.Column("open_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("registry_version", sa.String(length=32), nullable=False),
        sa.Column("candle_provenance", sa.String(length=32), nullable=False),
        sa.Column("values", JSON_TYPE, nullable=False),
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
        sa.UniqueConstraint(
            "source",
            "symbol",
            "timeframe",
            "open_time",
            "registry_version",
            name="uq_indicator_snapshot_identity",
        ),
    )
    op.create_index(
        "ix_indicator_snapshots_lookup",
        "indicator_snapshots",
        ["symbol", "timeframe", "registry_version", "open_time"],
    )

    op.create_table(
        "technical_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("timeframe", sa.String(length=8), nullable=False),
        sa.Column("open_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("registry_version", sa.String(length=32), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("family", sa.String(length=32), nullable=False),
        sa.Column("direction", sa.String(length=16), nullable=False),
        sa.Column("candle_provenance", sa.String(length=32), nullable=False),
        sa.Column("payload", JSON_TYPE, nullable=False),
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
            "open_time",
            "event_type",
            "registry_version",
            name="uq_technical_event_identity",
        ),
    )
    op.create_index(
        "ix_technical_events_lookup",
        "technical_events",
        ["symbol", "timeframe", "registry_version", "open_time"],
    )
    op.create_index(
        "ix_technical_events_type",
        "technical_events",
        ["symbol", "timeframe", "event_type", "open_time"],
    )


def downgrade() -> None:
    op.drop_index("ix_technical_events_type", table_name="technical_events")
    op.drop_index("ix_technical_events_lookup", table_name="technical_events")
    op.drop_table("technical_events")
    op.drop_index("ix_indicator_snapshots_lookup", table_name="indicator_snapshots")
    op.drop_table("indicator_snapshots")
