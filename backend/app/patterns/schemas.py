from datetime import datetime

from pydantic import BaseModel

from app.patterns.registry import PatternDefinition


class PatternDefinitionResponse(BaseModel):
    pattern_type: str
    label: str
    family: str
    description: str

    @classmethod
    def from_definition(cls, definition: PatternDefinition) -> "PatternDefinitionResponse":
        return cls(
            pattern_type=definition.pattern_type,
            label=definition.label,
            family=definition.family,
            description=definition.description,
        )


class PivotResponse(BaseModel):
    kind: str
    pivot_time: datetime
    confirmed_at: datetime
    price: float
    candle_provenance: str


class ChartPatternResponse(BaseModel):
    pattern_key: str
    pattern_type: str
    label: str
    family: str
    direction: str
    status: str
    start_time: datetime
    detected_at: datetime
    end_time: datetime
    confirmed_at: datetime | None
    failed_at: datetime | None
    invalidated_at: datetime | None
    breakout_level: float | None
    candle_provenance: str
    points: list[dict[str, float | str]]
    segments: list[dict[str, float | str]]
    metadata: dict[str, float | str | None]


class PatternTransitionResponse(BaseModel):
    pattern_key: str
    pattern_type: str
    label: str
    status: str
    occurred_at: datetime
    candle_provenance: str
    payload: dict[str, float | str | None]


class PatternStatusResponse(BaseModel):
    source: str
    symbol: str
    timeframe: str
    registry_version: str
    pivots: int
    patterns: int
    forming: int
    confirmed: int
    failed: int
    invalidated: int
