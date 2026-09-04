"""add candle provenance for continuity reconstruction

Revision ID: 0004_candle_provenance
Revises: 0003_structural_gaps
Create Date: 2026-09-04
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision = "0004_candle_provenance"
down_revision = "0003_structural_gaps"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "candles",
        sa.Column("provenance", sa.String(length=32), server_default="native", nullable=False),
    )
    op.add_column("candles", sa.Column("source_symbol", sa.String(length=32), nullable=True))
    op.add_column("candles", sa.Column("provenance_note", sa.String(length=255), nullable=True))
    op.create_index(
        "ix_candles_provenance_lookup",
        "candles",
        ["symbol", "timeframe", "provenance", "open_time"],
        unique=False,
    )
    op.add_column(
        "market_data_coverage",
        sa.Column("native_candle_count", sa.BigInteger(), server_default="0", nullable=False),
    )
    op.add_column(
        "market_data_coverage",
        sa.Column("synthetic_candle_count", sa.BigInteger(), server_default="0", nullable=False),
    )
    op.execute("UPDATE market_data_coverage SET native_candle_count = candle_count")


def downgrade() -> None:
    op.drop_column("market_data_coverage", "synthetic_candle_count")
    op.drop_column("market_data_coverage", "native_candle_count")
    op.drop_index("ix_candles_provenance_lookup", table_name="candles")
    op.drop_column("candles", "provenance_note")
    op.drop_column("candles", "source_symbol")
    op.drop_column("candles", "provenance")
