from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, DateTime, Index, Integer, Numeric, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ZigZagSwing(Base):
    __tablename__ = "zigzag_swings"
    __table_args__ = (
        UniqueConstraint(
            "source",
            "symbol",
            "timeframe",
            "pivot_time",
            "kind",
            "registry_version",
            name="uq_zigzag_swing_identity",
        ),
        Index(
            "ix_zigzag_swings_lookup",
            "symbol",
            "timeframe",
            "registry_version",
            "pivot_time",
        ),
        Index(
            "ix_zigzag_swings_confirmed",
            "symbol",
            "timeframe",
            "registry_version",
            "confirmed_at",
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
    atr_at_pivot: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False)
    reversal_threshold: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False)
    amplitude_pct: Mapped[Decimal | None] = mapped_column(Numeric(38, 18), nullable=True)
    amplitude_atr: Mapped[Decimal | None] = mapped_column(Numeric(38, 18), nullable=True)
    bars_from_previous: Mapped[int | None] = mapped_column(Integer, nullable=True)
    candle_provenance: Mapped[str] = mapped_column(String(32), nullable=False)
    confirmation_candle_provenance: Mapped[str] = mapped_column(String(32), nullable=False)
    candle_index: Mapped[int] = mapped_column(BigInteger, nullable=False)
    confirmed_index: Mapped[int] = mapped_column(BigInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
