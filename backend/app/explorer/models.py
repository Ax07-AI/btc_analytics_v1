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


class AnalysisDefinition(Base):
    __tablename__ = "analysis_definitions"
    __table_args__ = (
        Index(
            "ix_analysis_definitions_lookup",
            "symbol",
            "is_archived",
            "updated_at",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer(), "sqlite"), primary_key=True, autoincrement=True
    )
    definition_key: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    query_kind: Mapped[str] = mapped_column(String(24), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    current_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    parent_definition_key: Mapped[str | None] = mapped_column(String(36), nullable=True)
    parent_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )


class AnalysisDefinitionRevision(Base):
    __tablename__ = "analysis_definition_revisions"
    __table_args__ = (
        UniqueConstraint(
            "definition_key",
            "revision",
            name="uq_analysis_definition_revision",
        ),
        Index(
            "ix_analysis_definition_revisions_lookup",
            "definition_key",
            "revision",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer(), "sqlite"), primary_key=True, autoincrement=True
    )
    definition_key: Mapped[str] = mapped_column(String(36), nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    query_kind: Mapped[str] = mapped_column(String(24), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    definition: Mapped[dict[str, object]] = mapped_column(JSON_TYPE, nullable=False)
    horizons: Mapped[list[int]] = mapped_column(JSON_TYPE, nullable=False)
    thresholds: Mapped[dict[str, float | None]] = mapped_column(JSON_TYPE, nullable=False)
    anchor_provenance_filter: Mapped[str] = mapped_column(String(24), nullable=False)
    indicator_registry_version: Mapped[str] = mapped_column(String(32), nullable=False)
    event_registry_version: Mapped[str] = mapped_column(String(32), nullable=False)
    pattern_registry_version: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
