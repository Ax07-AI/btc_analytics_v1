from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.contexts.schemas import ContextResolveRequest
from app.forward_analysis.schemas import ForwardAnalysisResponse
from app.sequences.schemas import SequenceResolveRequest

AnchorProvenanceFilter = Literal["all", "native_only", "synthetic_only"]
QueryKind = Literal["context", "sequence"]


class AnalysisDefinitionPayload(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    timeframe: str
    context: ContextResolveRequest | None = None
    sequence: SequenceResolveRequest | None = None
    horizons: list[int] = Field(default_factory=lambda: [1, 3, 5, 10, 20], min_length=1)
    first_hit_up_pct: float | None = Field(default=None, gt=0, le=100)
    first_hit_down_pct: float | None = Field(default=None, gt=0, le=100)
    anchor_provenance_filter: AnchorProvenanceFilter = "all"

    @model_validator(mode="after")
    def validate_definition(self) -> "AnalysisDefinitionPayload":
        if (self.context is None) == (self.sequence is None):
            raise ValueError("Provide exactly one of context or sequence")
        if self.context is not None:
            nested_timeframe = self.context.timeframe
        else:
            assert self.sequence is not None
            nested_timeframe = self.sequence.timeframe
        if nested_timeframe != self.timeframe:
            raise ValueError("Nested definition timeframe must match timeframe")
        if (self.first_hit_up_pct is None) != (self.first_hit_down_pct is None):
            raise ValueError("first-hit requires both thresholds")
        if any(value < 1 or value > 2_000 for value in self.horizons):
            raise ValueError("Horizons must be between 1 and 2000 candles")
        return self


class AnalysisDefinitionUpdateRequest(AnalysisDefinitionPayload):
    expected_revision: int = Field(ge=1)


class AnalysisDefinitionDuplicateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    revision: int | None = Field(default=None, ge=1)


class AnalysisDefinitionArchiveRequest(BaseModel):
    archived: bool


class AnalysisDefinitionRunRequest(BaseModel):
    revision: int | None = Field(default=None, ge=1)
    persist_run: bool = True


class AnalysisDefinitionRevisionResponse(BaseModel):
    definition_key: str
    revision: int
    name: str
    description: str | None
    query_kind: str
    timeframe: str
    definition: dict[str, object]
    horizons: list[int]
    thresholds: dict[str, float | None]
    anchor_provenance_filter: str
    indicator_registry_version: str
    event_registry_version: str
    pattern_registry_version: str
    created_at: datetime


class AnalysisDefinitionResponse(BaseModel):
    definition_key: str
    source: str
    symbol: str
    name: str
    description: str | None
    query_kind: str
    timeframe: str
    current_revision: int
    is_archived: bool
    parent_definition_key: str | None
    parent_revision: int | None
    created_at: datetime
    updated_at: datetime
    revision: AnalysisDefinitionRevisionResponse


class AnalysisDefinitionListItemResponse(BaseModel):
    definition_key: str
    name: str
    description: str | None
    query_kind: str
    timeframe: str
    current_revision: int
    is_archived: bool
    parent_definition_key: str | None
    parent_revision: int | None
    created_at: datetime
    updated_at: datetime


class AnalysisDefinitionListResponse(BaseModel):
    total: int
    items: list[AnalysisDefinitionListItemResponse]


class AnalysisDefinitionRevisionListResponse(BaseModel):
    definition_key: str
    current_revision: int
    revisions: list[AnalysisDefinitionRevisionResponse]


class AnalysisRunListItemResponse(BaseModel):
    run_key: str
    timeframe: str
    query_kind: str
    engine_version: str
    anchor_provenance_filter: str
    saved_definition_key: str | None
    saved_definition_revision: int | None
    anchor_count: int
    horizons: list[int]
    created_at: datetime


class AnalysisRunListResponse(BaseModel):
    total: int
    items: list[AnalysisRunListItemResponse]


class RunComparisonRequest(BaseModel):
    run_keys: list[str] = Field(min_length=2, max_length=8)


class RunComparisonHorizonEntry(BaseModel):
    run_key: str
    complete_occurrences: int
    incomplete_occurrences: int
    positive_returns: int
    negative_returns: int
    mean_return_pct: float | None
    median_return_pct: float | None
    p25_return_pct: float | None
    p75_return_pct: float | None
    mean_max_upside_pct: float | None
    mean_max_downside_pct: float | None
    first_hit_counts: dict[str, int]


class RunComparisonHorizon(BaseModel):
    horizon: int
    entries: list[RunComparisonHorizonEntry]


class RunComparisonRun(BaseModel):
    run_key: str
    timeframe: str
    query_kind: str
    engine_version: str
    indicator_registry_version: str
    event_registry_version: str
    pattern_registry_version: str
    anchor_provenance_filter: str
    saved_definition_key: str | None
    saved_definition_revision: int | None
    anchor_count: int
    horizons: list[int]
    created_at: datetime


class RunComparisonResponse(BaseModel):
    comparable_horizons: list[int]
    warnings: list[str]
    runs: list[RunComparisonRun]
    horizons: list[RunComparisonHorizon]


class AnalysisDefinitionRunResponse(BaseModel):
    definition_key: str
    revision: int
    result: ForwardAnalysisResponse
