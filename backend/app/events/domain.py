from dataclasses import dataclass
from datetime import datetime
from typing import Literal

EventDirection = Literal["up", "down", "neutral"]


@dataclass(frozen=True, slots=True)
class EventOccurrence:
    source: str
    symbol: str
    timeframe: str
    open_time: datetime
    event_type: str
    family: str
    direction: EventDirection
    candle_provenance: str
    payload: dict[str, float | str | None]
