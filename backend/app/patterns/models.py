from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
    BigInteger,
    DateTime,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

JSON_TYPE = JSON().with_variant(JSONB(), "postgresql")


class PricePivot(Base):
    __tablename__ = "price_pivots"
    __table_args__ = (
        UniqueConstraint(
            "source",
            "symbol",
            "timeframe",
            "pivot_time",
            "kind",
            "registry_version",
            name="uq_price_pivot_identity",
        ),
        Index(
            "ix_price_pivots_lookup",
            "symbol",
            "timeframe",
            "registry_version",
            "pivot_time",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer(), "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    registry_version: Mapped[str] = mapped_column(String(32), nullable=False)
    kind: Mapped[str] = mapped_column(String(8), nullable=False)
    pivot_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    confirmed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False)
    candle_provenance: Mapped[str] = mapped_column(String(32), nullable=False)
    candle_index: Mapped[int] = mapped_column(BigInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )


class ChartPattern(Base):
    __tablename__ = "chart_patterns"
    __table_args__ = (
        UniqueConstraint(
            "source",
            "symbol",
            "timeframe",
            "pattern_key",
            "registry_version",
            name="uq_chart_pattern_identity",
        ),
        Index(
            "ix_chart_patterns_lookup",
            "symbol",
            "timeframe",
            "registry_version",
            "detected_at",
        ),
        Index(
            "ix_chart_patterns_type_status",
            "symbol",
            "timeframe",
            "pattern_type",
            "status",
            "detected_at",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer(), "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    registry_version: Mapped[str] = mapped_column(String(32), nullable=False)
    pattern_key: Mapped[str] = mapped_column(String(32), nullable=False)
    pattern_type: Mapped[str] = mapped_column(String(64), nullable=False)
    family: Mapped[str] = mapped_column(String(32), nullable=False)
    direction: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    failed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    invalidated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    breakout_level: Mapped[Decimal | None] = mapped_column(
        Numeric(38, 18),
        nullable=True,
    )
    candle_provenance: Mapped[str] = mapped_column(String(32), nullable=False)
    points: Mapped[list[dict[str, float | str]]] = mapped_column(
        JSON_TYPE,
        nullable=False,
    )
    segments: Mapped[list[dict[str, float | str]]] = mapped_column(
        JSON_TYPE,
        nullable=False,
    )
    metadata_json: Mapped[dict[str, float | str | None]] = mapped_column(
        "metadata",
        JSON_TYPE,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )


class PatternTransition(Base):
    __tablename__ = "pattern_transitions"
    __table_args__ = (
        UniqueConstraint(
            "source",
            "symbol",
            "timeframe",
            "pattern_key",
            "registry_version",
            "status",
            "occurred_at",
            name="uq_pattern_transition_identity",
        ),
        Index(
            "ix_pattern_transitions_lookup",
            "symbol",
            "timeframe",
            "registry_version",
            "occurred_at",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer(), "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    registry_version: Mapped[str] = mapped_column(String(32), nullable=False)
    pattern_key: Mapped[str] = mapped_column(String(32), nullable=False)
    pattern_type: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    candle_provenance: Mapped[str] = mapped_column(String(32), nullable=False)
    payload: Mapped[dict[str, float | str | None]] = mapped_column(
        JSON_TYPE,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
