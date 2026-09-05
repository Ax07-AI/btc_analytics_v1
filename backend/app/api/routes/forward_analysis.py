from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.contexts.schemas import (
    ContextResolveRequest,
    ContextResolveResponse,
    ResolvedAnchorResponse,
)
from app.contexts.service import CONTEXT_ENGINE_VERSION, ContextResolver
from app.core.config import Settings, get_settings
from app.db.session import get_db_session
from app.forward_analysis.domain import AnchorOutcome, HorizonStatistics
from app.forward_analysis.engine import FORWARD_ENGINE_VERSION
from app.forward_analysis.repository import AnalysisRunRepository
from app.forward_analysis.schemas import (
    AnalysisRunResponse,
    AnchorOutcomeResponse,
    ForwardAnalysisRequest,
    ForwardAnalysisResponse,
    HorizonOutcomeResponse,
    HorizonStatisticsResponse,
)
from app.forward_analysis.service import ForwardAnalysisService
from app.sequences.schemas import (
    SequenceOccurrenceResponse,
    SequenceResolveRequest,
    SequenceResolveResponse,
    SequenceStepResponse,
)
from app.sequences.service import SEQUENCE_ENGINE_VERSION, SequenceResolver

router = APIRouter(prefix="/analysis", tags=["forward-analysis"])


@router.post("/resolve", response_model=ContextResolveResponse)
def resolve_context(
    payload: ContextResolveRequest,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ContextResolveResponse:
    try:
        rows = ContextResolver(session, symbol=settings.symbol).resolve(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return ContextResolveResponse(
        symbol=settings.symbol,
        timeframe=payload.timeframe,
        engine_version=CONTEXT_ENGINE_VERSION,
        occurrence_count=len(rows),
        occurrences=[
            ResolvedAnchorResponse(
                occurrence_key=row.occurrence_key,
                anchor_time=row.anchor_time,
                reference_close=row.reference_close,
                candle_provenance=row.candle_provenance,
                anchor_kind=row.anchor_kind,
                anchor_type=row.anchor_type,
                anchor_evidence=row.anchor_evidence,
                matched_conditions=list(row.matched_conditions),
            )
            for row in rows
        ],
    )


@router.post("/resolve-sequence", response_model=SequenceResolveResponse)
def resolve_sequence(
    payload: SequenceResolveRequest,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> SequenceResolveResponse:
    try:
        rows = SequenceResolver(session, symbol=settings.symbol).resolve(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return SequenceResolveResponse(
        symbol=settings.symbol,
        timeframe=payload.timeframe,
        engine_version=SEQUENCE_ENGINE_VERSION,
        occurrence_count=len(rows),
        occurrences=[
            SequenceOccurrenceResponse(
                occurrence_key=row.anchor.occurrence_key,
                anchor_time=row.anchor.anchor_time,
                reference_close=row.anchor.reference_close,
                candle_provenance=row.anchor.candle_provenance,
                matched_conditions=list(row.anchor.matched_conditions),
                steps=[
                    SequenceStepResponse(
                        step_index=index,
                        occurred_at=step.occurred_at,
                        kind=step.kind,
                        item_type=step.item_type,
                        evidence=step.evidence,
                    )
                    for index, step in enumerate(row.steps, start=1)
                ],
            )
            for row in rows
        ],
    )


@router.post("/forward", response_model=ForwardAnalysisResponse)
def forward_analysis(
    payload: ForwardAnalysisRequest,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ForwardAnalysisResponse:
    try:
        run_key, query_kind, anchors, outcomes, statistics = ForwardAnalysisService(
            session, symbol=settings.symbol
        ).run(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return build_forward_response(
        payload=payload,
        symbol=settings.symbol,
        run_key=run_key,
        query_kind=query_kind,
        anchor_count=len(anchors),
        outcomes=outcomes,
        statistics=statistics,
    )


@router.get("/runs/{run_key}", response_model=AnalysisRunResponse)
def get_run(
    run_key: str,
    session: Annotated[Session, Depends(get_db_session)],
) -> AnalysisRunResponse:
    row = AnalysisRunRepository(session).get(run_key)
    if row is None:
        raise HTTPException(status_code=404, detail="Analysis run not found")
    return AnalysisRunResponse(
        run_key=row.run_key,
        source=row.source,
        symbol=row.symbol,
        timeframe=row.timeframe,
        engine_version=row.engine_version,
        query_kind=row.query_kind,
        definition=row.definition,
        horizons=row.horizons,
        thresholds=row.thresholds,
        indicator_registry_version=row.indicator_registry_version,
        event_registry_version=row.event_registry_version,
        pattern_registry_version=row.pattern_registry_version,
        anchor_provenance_filter=row.anchor_provenance_filter,
        saved_definition_key=row.saved_definition_key,
        saved_definition_revision=row.saved_definition_revision,
        anchor_count=row.anchor_count,
        summary=row.summary,
        created_at=row.created_at,
    )


def build_forward_response(
    *,
    payload: ForwardAnalysisRequest,
    symbol: str,
    run_key: str | None,
    query_kind: str,
    anchor_count: int,
    outcomes: list[AnchorOutcome],
    statistics: list[HorizonStatistics],
) -> ForwardAnalysisResponse:
    return ForwardAnalysisResponse(
        run_key=run_key,
        symbol=symbol,
        timeframe=payload.timeframe,
        engine_version=FORWARD_ENGINE_VERSION,
        query_kind=query_kind,
        anchor_count=anchor_count,
        horizons=sorted(set(payload.horizons)),
        statistics=[
            HorizonStatisticsResponse(
                horizon=item.horizon,
                total_occurrences=item.total_occurrences,
                complete_occurrences=item.complete_occurrences,
                incomplete_occurrences=item.incomplete_occurrences,
                positive_returns=item.positive_returns,
                zero_returns=item.zero_returns,
                negative_returns=item.negative_returns,
                mean_return_pct=item.mean_return_pct,
                median_return_pct=item.median_return_pct,
                min_return_pct=item.min_return_pct,
                max_return_pct=item.max_return_pct,
                p25_return_pct=item.p25_return_pct,
                p75_return_pct=item.p75_return_pct,
                mean_max_upside_pct=item.mean_max_upside_pct,
                median_max_upside_pct=item.median_max_upside_pct,
                mean_max_downside_pct=item.mean_max_downside_pct,
                median_max_downside_pct=item.median_max_downside_pct,
                first_hit_counts=item.first_hit_counts,
            )
            for item in statistics
        ],
        occurrences=[
            AnchorOutcomeResponse(
                occurrence_key=row.occurrence_key,
                anchor_time=row.anchor_time,
                reference_close=row.reference_close,
                candle_provenance=row.candle_provenance,
                horizons=[HorizonOutcomeResponse(**asdict(item)) for item in row.outcomes],
            )
            for row in outcomes
        ],
    )
