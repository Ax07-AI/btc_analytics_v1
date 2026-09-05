from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

IndicatorOperator = Literal["gt", "gte", "lt", "lte", "eq", "between"]
AnchorKind = Literal["event", "pattern_transition"]
ConditionKind = Literal["indicator", "event", "pattern_transition"]
PatternStatus = Literal["forming", "confirmed", "failed", "invalidated"]


class TimeRange(BaseModel):
    from_time: datetime | None = Field(default=None, alias="from")
    to_time: datetime | None = Field(default=None, alias="to")

    model_config = ConfigDict(populate_by_name=True)


class AnchorSpec(BaseModel):
    kind: AnchorKind
    event_type: str | None = None
    pattern_type: str | None = None
    status: PatternStatus | None = None


class ConditionSpec(BaseModel):
    kind: ConditionKind
    indicator_key: str | None = None
    op: IndicatorOperator | None = None
    value: float | None = None
    min_value: float | None = None
    max_value: float | None = None
    event_type: str | None = None
    pattern_type: str | None = None
    status: PatternStatus | None = None
    within_previous_bars: int = Field(default=0, ge=0, le=500)
    min_quality_score: float | None = Field(default=None, ge=0, le=100)


class ContextResolveRequest(BaseModel):
    timeframe: str
    range: TimeRange = Field(default_factory=TimeRange)
    anchor: AnchorSpec
    conditions: list[ConditionSpec] = Field(default_factory=list, max_length=25)
    max_occurrences: int = Field(default=500, ge=1, le=5_000)


class ConditionEvidenceResponse(BaseModel):
    kind: str
    key: str
    matched_at: datetime
    value: float | str | int | bool | None = None
    details: dict[str, float | str | int | bool | None] = Field(default_factory=dict)


class ResolvedAnchorResponse(BaseModel):
    occurrence_key: str
    anchor_time: datetime
    reference_close: float
    candle_provenance: str
    anchor_kind: str
    anchor_type: str
    anchor_evidence: dict[str, float | str | int | bool | None]
    matched_conditions: list[dict[str, float | str | int | bool | None]]


class ContextResolveResponse(BaseModel):
    symbol: str
    timeframe: str
    engine_version: str
    occurrence_count: int
    occurrences: list[ResolvedAnchorResponse]
