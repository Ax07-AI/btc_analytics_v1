from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Candle(Base):
    __tablename__ = "candles"
    __table_args__ = (
        UniqueConstraint(
            "source", "symbol", "timeframe", "open_time", name="uq_candles_identity"
        ),
        Index("ix_candles_symbol_timeframe_open_time", "symbol", "timeframe", "open_time"),
        Index("ix_candles_closed_lookup", "symbol", "timeframe", "is_closed", "open_time"),
        Index("ix_candles_provenance_lookup", "symbol", "timeframe", "provenance", "open_time"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer(), "sqlite"), primary_key=True, autoincrement=True
    )
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    open_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    close_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    open: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False)
    high: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False)
    low: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False)
    close: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False)
    volume: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False)
    quote_volume: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False)
    trade_count: Mapped[int] = mapped_column(BigInteger, nullable=False)
    taker_buy_base_volume: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False)
    taker_buy_quote_volume: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False)
    is_closed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    provenance: Mapped[str] = mapped_column(
        String(32), nullable=False, default="native", server_default="native"
    )
    source_symbol: Mapped[str | None] = mapped_column(String(32), nullable=True)
    provenance_note: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )


class MarketDataCoverage(Base):
    __tablename__ = "market_data_coverage"
    __table_args__ = (
        UniqueConstraint(
            "source", "symbol", "timeframe", name="uq_market_data_coverage_identity"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    first_open_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_open_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_closed_open_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    candle_count: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    native_candle_count: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    synthetic_candle_count: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    closed_candle_count: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    gap_count: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    structural_gap_count: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    unexpected_gap_count: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    historical_complete: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    backfill_cursor_open_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_integrity_check_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
