from datetime import datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

JSON_TYPE = JSON().with_variant(JSONB(), "postgresql")


class PatternCalibrationRun(Base):
    __tablename__ = "pattern_calibration_runs"
    __table_args__ = (
        UniqueConstraint(
            "source",
            "symbol",
            "timeframe",
            "calibration_version",
            name="uq_pattern_calibration_snapshot",
        ),
        Index(
            "ix_pattern_calibration_runs_lookup",
            "symbol",
            "timeframe",
            "calibration_version",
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
    calibration_version: Mapped[str] = mapped_column(String(32), nullable=False)
    pattern_registry_version: Mapped[str] = mapped_column(String(32), nullable=False)
    zigzag_registry_version: Mapped[str] = mapped_column(String(32), nullable=False)
    p5_candidates: Mapped[int] = mapped_column(Integer, nullable=False)
    p5_accepted: Mapped[int] = mapped_column(Integer, nullable=False)
    zigzag_candidates: Mapped[int] = mapped_column(Integer, nullable=False)
    zigzag_accepted: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )


class PatternCandidateDiagnostic(Base):
    __tablename__ = "pattern_candidate_diagnostics"
    __table_args__ = (
        UniqueConstraint(
            "source",
            "symbol",
            "timeframe",
            "calibration_version",
            "candidate_key",
            name="uq_pattern_candidate_diagnostic",
        ),
        Index(
            "ix_pattern_candidate_diagnostics_lookup",
            "symbol",
            "timeframe",
            "calibration_version",
            "pivot_source",
            "detected_at",
        ),
        Index(
            "ix_pattern_candidate_diagnostics_pattern",
            "symbol",
            "timeframe",
            "pattern_type",
            "accepted",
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
    calibration_version: Mapped[str] = mapped_column(String(32), nullable=False)
    candidate_key: Mapped[str] = mapped_column(String(32), nullable=False)
    pivot_source: Mapped[str] = mapped_column(String(32), nullable=False)
    candidate_family: Mapped[str] = mapped_column(String(32), nullable=False)
    pattern_type: Mapped[str] = mapped_column(String(64), nullable=False)
    accepted: Mapped[bool] = mapped_column(Boolean, nullable=False)
    pattern_key: Mapped[str | None] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    rejection_reasons: Mapped[list[str]] = mapped_column(JSON_TYPE, nullable=False)
    diagnostic_flags: Mapped[list[str]] = mapped_column(JSON_TYPE, nullable=False)
    metrics: Mapped[dict[str, float | str | None]] = mapped_column(JSON_TYPE, nullable=False)
    points: Mapped[list[dict[str, float | str]]] = mapped_column(JSON_TYPE, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
