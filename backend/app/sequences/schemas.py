from datetime import datetime

from pydantic import BaseModel, Field

from app.contexts.schemas import AnchorSpec, ConditionSpec, TimeRange


class SequenceStepSpec(BaseModel):
    item: AnchorSpec
    within_bars: int | None = Field(default=None, ge=1, le=500)


class SequenceResolveRequest(BaseModel):
    timeframe: str
    range: TimeRange = Field(default_factory=TimeRange)
    steps: list[SequenceStepSpec] = Field(min_length=2, max_length=10)
    final_conditions: list[ConditionSpec] = Field(default_factory=list, max_length=25)
    max_occurrences: int = Field(default=500, ge=1, le=5_000)


class SequenceStepResponse(BaseModel):
    step_index: int
    occurred_at: datetime
    kind: str
    item_type: str
    evidence: dict[str, float | str | int | bool | None]


class SequenceOccurrenceResponse(BaseModel):
    occurrence_key: str
    anchor_time: datetime
    reference_close: float
    candle_provenance: str
    matched_conditions: list[dict[str, float | str | int | bool | None]]
    steps: list[SequenceStepResponse]


class SequenceResolveResponse(BaseModel):
    symbol: str
    timeframe: str
    engine_version: str
    occurrence_count: int
    occurrences: list[SequenceOccurrenceResponse]
