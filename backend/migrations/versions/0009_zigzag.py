"""add causal zigzag swings

Revision ID: 0009_zigzag
Revises: 0008_context_explorer
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009_zigzag"
down_revision: str | None = "0008_context_explorer"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "zigzag_swings",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("timeframe", sa.String(length=8), nullable=False),
        sa.Column("registry_version", sa.String(length=32), nullable=False),
        sa.Column("kind", sa.String(length=8), nullable=False),
        sa.Column("pivot_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("price", sa.Numeric(38, 18), nullable=False),
        sa.Column("atr_at_pivot", sa.Numeric(38, 18), nullable=False),
        sa.Column("reversal_threshold", sa.Numeric(38, 18), nullable=False),
        sa.Column("amplitude_pct", sa.Numeric(38, 18), nullable=True),
        sa.Column("amplitude_atr", sa.Numeric(38, 18), nullable=True),
        sa.Column("bars_from_previous", sa.Integer(), nullable=True),
        sa.Column("candle_provenance", sa.String(length=32), nullable=False),
        sa.Column("confirmation_candle_provenance", sa.String(length=32), nullable=False),
        sa.Column("candle_index", sa.BigInteger(), nullable=False),
        sa.Column("confirmed_index", sa.BigInteger(), nullable=False),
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
            "pivot_time",
            "kind",
            "registry_version",
            name="uq_zigzag_swing_identity",
        ),
    )
    op.create_index(
        "ix_zigzag_swings_lookup",
        "zigzag_swings",
        ["symbol", "timeframe", "registry_version", "pivot_time"],
    )
    op.create_index(
        "ix_zigzag_swings_confirmed",
        "zigzag_swings",
        ["symbol", "timeframe", "registry_version", "confirmed_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_zigzag_swings_confirmed", table_name="zigzag_swings")
    op.drop_index("ix_zigzag_swings_lookup", table_name="zigzag_swings")
    op.drop_table("zigzag_swings")
