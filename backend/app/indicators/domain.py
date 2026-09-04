from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class IndicatorPoint:
    source: str
    symbol: str
    timeframe: str
    open_time: datetime
    candle_provenance: str
    values: dict[str, float | None]
