from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

PivotKind = Literal["high", "low"]
PatternStatus = Literal["forming", "confirmed", "failed", "invalidated"]
PatternDirection = Literal["up", "down", "neutral"]


@dataclass(frozen=True, slots=True)
class PivotPoint:
    kind: PivotKind
    pivot_time: datetime
    confirmed_at: datetime
    price: Decimal
    candle_provenance: str
    candle_index: int


@dataclass(frozen=True, slots=True)
class PatternTransitionPoint:
    status: PatternStatus
    occurred_at: datetime
    candle_provenance: str
    payload: dict[str, float | str | None]


@dataclass(frozen=True, slots=True)
class PatternOccurrence:
    pattern_key: str
    pattern_type: str
    family: str
    direction: PatternDirection
    status: PatternStatus
    start_time: datetime
    detected_at: datetime
    end_time: datetime
    confirmed_at: datetime | None
    failed_at: datetime | None
    invalidated_at: datetime | None
    breakout_level: Decimal | None
    candle_provenance: str
    points: list[dict[str, float | str]]
    segments: list[dict[str, float | str]]
    metadata: dict[str, float | str | None]
    transitions: list[PatternTransitionPoint]
