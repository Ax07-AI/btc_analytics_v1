from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

ZigZagKind = Literal["high", "low"]


@dataclass(frozen=True, slots=True)
class ZigZagSwingPoint:
    kind: ZigZagKind
    pivot_time: datetime
    confirmed_at: datetime
    price: Decimal
    atr_at_pivot: float
    reversal_threshold: float
    amplitude_pct: float | None
    amplitude_atr: float | None
    bars_from_previous: int | None
    candle_provenance: str
    confirmation_candle_provenance: str
    candle_index: int
    confirmed_index: int
