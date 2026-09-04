from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

GapKind = Literal["structural", "unexpected"]
CandleProvenance = Literal["native", "synthetic_proxy"]


@dataclass(frozen=True, slots=True)
class MarketCandle:
    source: str
    symbol: str
    timeframe: str
    open_time: datetime
    close_time: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    quote_volume: Decimal
    trade_count: int
    taker_buy_base_volume: Decimal
    taker_buy_quote_volume: Decimal
    is_closed: bool
    provenance: CandleProvenance = "native"
    source_symbol: str | None = None
    provenance_note: str | None = None


@dataclass(frozen=True, slots=True)
class Gap:
    timeframe: str
    after_open_time: datetime
    before_open_time: datetime
    first_missing_open_time: datetime
    last_missing_open_time: datetime
    missing_candles: int
    kind: GapKind = "unexpected"
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class UpsertStats:
    inserted: int = 0
    updated: int = 0
    unchanged: int = 0

    def __add__(self, other: "UpsertStats") -> "UpsertStats":
        return UpsertStats(
            inserted=self.inserted + other.inserted,
            updated=self.updated + other.updated,
            unchanged=self.unchanged + other.unchanged,
        )
