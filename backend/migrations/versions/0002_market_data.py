"""add canonical Binance Spot market-data tables

Revision ID: 0002_market_data
Revises: 0001_bootstrap
Create Date: 2026-09-04
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision = "0002_market_data"
down_revision = "0001_bootstrap"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "candles",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("timeframe", sa.String(length=8), nullable=False),
        sa.Column("open_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("close_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("open", sa.Numeric(38, 18), nullable=False),
        sa.Column("high", sa.Numeric(38, 18), nullable=False),
        sa.Column("low", sa.Numeric(38, 18), nullable=False),
        sa.Column("close", sa.Numeric(38, 18), nullable=False),
        sa.Column("volume", sa.Numeric(38, 18), nullable=False),
        sa.Column("quote_volume", sa.Numeric(38, 18), nullable=False),
        sa.Column("trade_count", sa.BigInteger(), nullable=False),
        sa.Column("taker_buy_base_volume", sa.Numeric(38, 18), nullable=False),
        sa.Column("taker_buy_quote_volume", sa.Numeric(38, 18), nullable=False),
        sa.Column("is_closed", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "source", "symbol", "timeframe", "open_time", name="uq_candles_identity"
        ),
    )
    op.create_index(
        "ix_candles_symbol_timeframe_open_time",
        "candles",
        ["symbol", "timeframe", "open_time"],
        unique=False,
    )
    op.create_index(
        "ix_candles_closed_lookup",
        "candles",
        ["symbol", "timeframe", "is_closed", "open_time"],
        unique=False,
    )

    op.create_table(
        "market_data_coverage",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("timeframe", sa.String(length=8), nullable=False),
        sa.Column("first_open_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_open_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_closed_open_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("candle_count", sa.BigInteger(), server_default="0", nullable=False),
        sa.Column("closed_candle_count", sa.BigInteger(), server_default="0", nullable=False),
        sa.Column("gap_count", sa.BigInteger(), server_default="0", nullable=False),
        sa.Column("historical_complete", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("backfill_cursor_open_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_sync_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_integrity_check_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "source", "symbol", "timeframe", name="uq_market_data_coverage_identity"
        ),
    )


def downgrade() -> None:
    op.drop_table("market_data_coverage")
    op.drop_index("ix_candles_closed_lookup", table_name="candles")
    op.drop_index("ix_candles_symbol_timeframe_open_time", table_name="candles")
    op.drop_table("candles")
