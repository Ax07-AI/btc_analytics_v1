from dataclasses import asdict
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.market_data.service import SyncResult


class CandleResponse(BaseModel):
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
    provenance: Literal["native", "synthetic_proxy"]
    source_symbol: str | None = None
    provenance_note: str | None = None

    model_config = ConfigDict(from_attributes=True)


class CoverageResponse(BaseModel):
    source: str
    symbol: str
    timeframe: str
    configured: bool
    first_open_time: datetime | None = None
    last_open_time: datetime | None = None
    last_closed_open_time: datetime | None = None
    candle_count: int = 0
    native_candle_count: int = 0
    synthetic_candle_count: int = 0
    closed_candle_count: int = 0
    gap_count: int = 0
    structural_gap_count: int = 0
    unexpected_gap_count: int = 0
    historical_complete: bool = False
    last_sync_at: datetime | None = None
    last_integrity_check_at: datetime | None = None


class GapResponse(BaseModel):
    timeframe: str
    after_open_time: datetime
    before_open_time: datetime
    first_missing_open_time: datetime
    last_missing_open_time: datetime
    missing_candles: int
    kind: Literal["structural", "unexpected"]
    reason: str | None = None


class SyncRequest(BaseModel):
    timeframes: list[str] | None = None
    mode: Literal["backfill", "incremental", "repair"] = "incremental"


class SyncResultResponse(BaseModel):
    symbol: str
    timeframe: str
    mode: Literal["backfill", "incremental", "repair"]
    pages: int
    inserted: int
    updated: int
    unchanged: int
    candle_count: int
    gap_count: int
    structural_gap_count: int
    unexpected_gap_count: int
    historical_complete: bool
    first_open_time: datetime | None
    last_open_time: datetime | None

    @classmethod
    def from_result(cls, result: SyncResult) -> "SyncResultResponse":
        return cls(**asdict(result))


class SyncResponse(BaseModel):
    results: list[SyncResultResponse] = Field(default_factory=list)
