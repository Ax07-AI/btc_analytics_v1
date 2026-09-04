from datetime import datetime

from sqlalchemy import JSON, BigInteger, DateTime, Index, Integer, String, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

JSON_TYPE = JSON().with_variant(JSONB(), "postgresql")


class TechnicalEvent(Base):
    __tablename__ = "technical_events"
    __table_args__ = (
        UniqueConstraint(
            "source",
            "symbol",
            "timeframe",
            "open_time",
            "event_type",
            "registry_version",
            name="uq_technical_event_identity",
        ),
        Index(
            "ix_technical_events_lookup",
            "symbol",
            "timeframe",
            "registry_version",
            "open_time",
        ),
        Index("ix_technical_events_type", "symbol", "timeframe", "event_type", "open_time"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer(), "sqlite"), primary_key=True, autoincrement=True
    )
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    open_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    registry_version: Mapped[str] = mapped_column(String(32), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    family: Mapped[str] = mapped_column(String(32), nullable=False)
    direction: Mapped[str] = mapped_column(String(16), nullable=False)
    candle_provenance: Mapped[str] = mapped_column(String(32), nullable=False)
    payload: Mapped[dict[str, float | str | None]] = mapped_column(JSON_TYPE, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
