from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db_session
from app.market_data.binance import SOURCE
from app.market_data.timeframes import validate_timeframe
from app.patterns.models import ChartPattern, PricePivot
from app.patterns.registry import PATTERN_BY_TYPE, PATTERN_REGISTRY_VERSION, PATTERNS
from app.patterns.repository import PatternRepository
from app.patterns.schemas import (
    ChartPatternResponse,
    PatternDefinitionResponse,
    PatternStatusResponse,
    PatternTransitionResponse,
    PivotResponse,
)

router = APIRouter(prefix="/patterns", tags=["patterns"])
VALID_STATUSES = {"forming", "confirmed", "failed", "invalidated"}


@router.get("/registry", response_model=list[PatternDefinitionResponse])
def registry() -> list[PatternDefinitionResponse]:
    return [PatternDefinitionResponse.from_definition(item) for item in PATTERNS]


@router.get("/status", response_model=PatternStatusResponse)
def status(
    timeframe: str,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> PatternStatusResponse:
    _validate_timeframe(timeframe)
    filters = (
        ChartPattern.source == SOURCE,
        ChartPattern.symbol == settings.symbol,
        ChartPattern.timeframe == timeframe,
        ChartPattern.registry_version == PATTERN_REGISTRY_VERSION,
    )
    pattern_count = int(
        session.scalar(select(func.count(ChartPattern.id)).where(*filters)) or 0
    )
    pivot_count = int(
        session.scalar(
            select(func.count(PricePivot.id)).where(
                PricePivot.source == SOURCE,
                PricePivot.symbol == settings.symbol,
                PricePivot.timeframe == timeframe,
                PricePivot.registry_version == PATTERN_REGISTRY_VERSION,
            )
        )
        or 0
    )
    counts: dict[str, int] = {}
    for name in VALID_STATUSES:
        counts[name] = int(
            session.scalar(
                select(func.count(ChartPattern.id)).where(
                    *filters,
                    ChartPattern.status == name,
                )
            )
            or 0
        )
    return PatternStatusResponse(
        source=SOURCE,
        symbol=settings.symbol,
        timeframe=timeframe,
        registry_version=PATTERN_REGISTRY_VERSION,
        pivots=pivot_count,
        patterns=pattern_count,
        forming=counts["forming"],
        confirmed=counts["confirmed"],
        failed=counts["failed"],
        invalidated=counts["invalidated"],
    )


@router.get("/pivots", response_model=list[PivotResponse])
def pivots(
    timeframe: str,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    from_time: Annotated[datetime | None, Query(alias="from")] = None,
    to_time: Annotated[datetime | None, Query(alias="to")] = None,
    limit: Annotated[int, Query(ge=1, le=10_000)] = 5_000,
) -> list[PivotResponse]:
    _validate_timeframe(timeframe)
    rows = PatternRepository(session).query_pivots(
        source=SOURCE,
        symbol=settings.symbol,
        timeframe=timeframe,
        registry_version=PATTERN_REGISTRY_VERSION,
        from_time=_utc(from_time),
        to_time=_utc(to_time),
        limit=limit,
    )
    return [
        PivotResponse(
            kind=row.kind,
            pivot_time=row.pivot_time,
            confirmed_at=row.confirmed_at,
            price=float(row.price),
            candle_provenance=row.candle_provenance,
        )
        for row in rows
    ]


@router.get("", response_model=list[ChartPatternResponse])
def patterns(
    timeframe: str,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    from_time: Annotated[datetime | None, Query(alias="from")] = None,
    to_time: Annotated[datetime | None, Query(alias="to")] = None,
    pattern_types: Annotated[list[str] | None, Query()] = None,
    statuses: Annotated[list[str] | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=5_000)] = 500,
) -> list[ChartPatternResponse]:
    _validate_timeframe(timeframe)
    _validate_filters(pattern_types, statuses)
    rows = PatternRepository(session).query_patterns(
        source=SOURCE,
        symbol=settings.symbol,
        timeframe=timeframe,
        registry_version=PATTERN_REGISTRY_VERSION,
        from_time=_utc(from_time),
        to_time=_utc(to_time),
        pattern_types=pattern_types,
        statuses=statuses,
        limit=limit,
    )
    return [
        ChartPatternResponse(
            pattern_key=row.pattern_key,
            pattern_type=row.pattern_type,
            label=PATTERN_BY_TYPE[row.pattern_type].label,
            family=row.family,
            direction=row.direction,
            status=row.status,
            start_time=row.start_time,
            detected_at=row.detected_at,
            end_time=row.end_time,
            confirmed_at=row.confirmed_at,
            failed_at=row.failed_at,
            invalidated_at=row.invalidated_at,
            breakout_level=(
                float(row.breakout_level)
                if row.breakout_level is not None
                else None
            ),
            candle_provenance=row.candle_provenance,
            points=row.points,
            segments=row.segments,
            metadata=row.metadata_json,
        )
        for row in rows
    ]


@router.get("/transitions", response_model=list[PatternTransitionResponse])
def transitions(
    timeframe: str,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    from_time: Annotated[datetime | None, Query(alias="from")] = None,
    to_time: Annotated[datetime | None, Query(alias="to")] = None,
    pattern_types: Annotated[list[str] | None, Query()] = None,
    statuses: Annotated[list[str] | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=10_000)] = 5_000,
) -> list[PatternTransitionResponse]:
    _validate_timeframe(timeframe)
    _validate_filters(pattern_types, statuses)
    rows = PatternRepository(session).query_transitions(
        source=SOURCE,
        symbol=settings.symbol,
        timeframe=timeframe,
        registry_version=PATTERN_REGISTRY_VERSION,
        from_time=_utc(from_time),
        to_time=_utc(to_time),
        pattern_types=pattern_types,
        statuses=statuses,
        limit=limit,
    )
    return [
        PatternTransitionResponse(
            pattern_key=row.pattern_key,
            pattern_type=row.pattern_type,
            label=PATTERN_BY_TYPE[row.pattern_type].label,
            status=row.status,
            occurred_at=row.occurred_at,
            candle_provenance=row.candle_provenance,
            payload=row.payload,
        )
        for row in rows
    ]


def _validate_timeframe(value: str) -> None:
    try:
        validate_timeframe(value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def _validate_filters(
    pattern_types: list[str] | None,
    statuses: list[str] | None,
) -> None:
    if pattern_types:
        unknown = sorted(set(pattern_types) - set(PATTERN_BY_TYPE))
        if unknown:
            raise HTTPException(
                status_code=422,
                detail=f"Unknown pattern types: {', '.join(unknown)}",
            )
    if statuses:
        unknown_status = sorted(set(statuses) - VALID_STATUSES)
        if unknown_status:
            raise HTTPException(
                status_code=422,
                detail=f"Unknown pattern statuses: {', '.join(unknown_status)}",
            )


def _utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        raise HTTPException(
            status_code=422,
            detail="Datetime filters must be timezone-aware",
        )
    return value.astimezone(UTC)
