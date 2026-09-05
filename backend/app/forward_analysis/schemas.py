from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.contexts.schemas import ContextResolveRequest
from app.sequences.schemas import SequenceResolveRequest


class ResolvedAnchorInput(BaseModel):
    occurrence_key: str
    anchor_time: datetime
    reference_close: float = Field(gt=0)
    candle_provenance: str
    anchor_kind: str = "manual"
    anchor_type: str = "manual"


class ForwardAnalysisRequest(BaseModel):
    timeframe: str
    context: ContextResolveRequest | None = None
    sequence: SequenceResolveRequest | None = None
    anchors: list[ResolvedAnchorInput] | None = Field(default=None, max_length=5_000)
    horizons: list[int] = Field(default_factory=lambda: [1, 3, 5, 10, 20], min_length=1)
    first_hit_up_pct: float | None = Field(default=None, gt=0, le=100)
    first_hit_down_pct: float | None = Field(default=None, gt=0, le=100)
    persist_run: bool = True
    anchor_provenance_filter: Literal["all", "native_only", "synthetic_only"] = "all"


class HorizonOutcomeResponse(BaseModel):
    horizon: int
    complete: bool
    available_bars: int
    incomplete_reason: Literal["end_of_series", "data_gap"] | None
    forward_return_pct: float | None
    max_upside_pct: float | None
    max_downside_pct: float | None
    time_to_max_upside_bars: int | None
    time_to_max_downside_bars: int | None
    first_hit: Literal["up", "down", "none", "ambiguous_same_candle"] | None
    first_hit_bars: int | None
    future_contains_synthetic: bool


class AnchorOutcomeResponse(BaseModel):
    occurrence_key: str
    anchor_time: datetime
    reference_close: float
    candle_provenance: str
    horizons: list[HorizonOutcomeResponse]


class HorizonStatisticsResponse(BaseModel):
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


class ForwardAnalysisResponse(BaseModel):
    run_key: str | None
    symbol: str
    timeframe: str
    engine_version: str
    query_kind: str
    anchor_count: int
    horizons: list[int]
    statistics: list[HorizonStatisticsResponse]
    occurrences: list[AnchorOutcomeResponse]


class AnalysisRunResponse(BaseModel):
    run_key: str
    source: str
    symbol: str
    timeframe: str
    engine_version: str
    query_kind: str
    definition: dict[str, object]
    horizons: list[int]
    thresholds: dict[str, float | None]
    indicator_registry_version: str
    event_registry_version: str
    pattern_registry_version: str
    anchor_provenance_filter: str
    saved_definition_key: str | None
    saved_definition_revision: int | None
    anchor_count: int
    summary: dict[str, object]
    created_at: datetime
