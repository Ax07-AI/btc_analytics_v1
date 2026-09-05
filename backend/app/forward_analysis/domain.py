from dataclasses import dataclass
from datetime import datetime
from typing import Literal

FirstHit = Literal["up", "down", "none", "ambiguous_same_candle"]
IncompleteReason = Literal["end_of_series", "data_gap"]


@dataclass(frozen=True, slots=True)
class HorizonOutcome:
    horizon: int
    complete: bool
    available_bars: int
    incomplete_reason: IncompleteReason | None
    forward_return_pct: float | None
    max_upside_pct: float | None
    max_downside_pct: float | None
    time_to_max_upside_bars: int | None
    time_to_max_downside_bars: int | None
    first_hit: FirstHit | None
    first_hit_bars: int | None
    future_contains_synthetic: bool


@dataclass(frozen=True, slots=True)
class AnchorOutcome:
    occurrence_key: str
    anchor_time: datetime
    reference_close: float
    candle_provenance: str
    outcomes: tuple[HorizonOutcome, ...]


@dataclass(frozen=True, slots=True)
class HorizonStatistics:
    horizon: int
    total_occurrences: int
    complete_occurrences: int
    incomplete_occurrences: int
    positive_returns: int
    zero_returns: int
    negative_returns: int
    mean_return_pct: float | None
    median_return_pct: float | None
    min_return_pct: float | None
    max_return_pct: float | None
    p25_return_pct: float | None
    p75_return_pct: float | None
    mean_max_upside_pct: float | None
    median_max_upside_pct: float | None
    mean_max_downside_pct: float | None
    median_max_downside_pct: float | None
    first_hit_counts: dict[str, int]
