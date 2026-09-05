from datetime import datetime

from sqlalchemy import JSON, BigInteger, DateTime, Index, Integer, String, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

JSON_TYPE = JSON().with_variant(JSONB(), "postgresql")


class AnalysisRun(Base):
    __tablename__ = "analysis_runs"
    __table_args__ = (
        Index("ix_analysis_runs_lookup", "symbol", "timeframe", "created_at"),
        Index("ix_analysis_runs_saved_definition", "saved_definition_key", "created_at"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer(), "sqlite"), primary_key=True, autoincrement=True
    )
    run_key: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    engine_version: Mapped[str] = mapped_column(String(32), nullable=False)
    query_kind: Mapped[str] = mapped_column(String(24), nullable=False)
    definition: Mapped[dict[str, object]] = mapped_column(JSON_TYPE, nullable=False)
    horizons: Mapped[list[int]] = mapped_column(JSON_TYPE, nullable=False)
    thresholds: Mapped[dict[str, float | None]] = mapped_column(JSON_TYPE, nullable=False)
    indicator_registry_version: Mapped[str] = mapped_column(String(32), nullable=False)
    event_registry_version: Mapped[str] = mapped_column(String(32), nullable=False)
    pattern_registry_version: Mapped[str] = mapped_column(String(32), nullable=False)
    anchor_provenance_filter: Mapped[str] = mapped_column(
        String(24), nullable=False, default="all"
    )
    saved_definition_key: Mapped[str | None] = mapped_column(String(36), nullable=True)
    saved_definition_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    anchor_count: Mapped[int] = mapped_column(Integer, nullable=False)
    summary: Mapped[dict[str, object]] = mapped_column(JSON_TYPE, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
