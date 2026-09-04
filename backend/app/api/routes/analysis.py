from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db_session
from app.events.models import TechnicalEvent
from app.events.registry import EVENT_BY_TYPE, EVENT_REGISTRY_VERSION, EVENTS
from app.events.repository import EventRepository
from app.events.schemas import EventDefinitionResponse, TechnicalEventResponse
from app.indicators.models import IndicatorSnapshot
from app.indicators.registry import INDICATOR_BY_KEY, INDICATORS, REGISTRY_VERSION
from app.indicators.repository import IndicatorRepository
from app.indicators.schemas import (
    AnalysisStatusResponse,
    IndicatorDefinitionResponse,
    IndicatorSnapshotResponse,
)
from app.market_data.binance import SOURCE
from app.market_data.timeframes import validate_timeframe

router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.get("/indicators/registry", response_model=list[IndicatorDefinitionResponse])
def indicator_registry() -> list[IndicatorDefinitionResponse]:
    return [IndicatorDefinitionResponse.from_definition(item) for item in INDICATORS]


@router.get("/events/registry", response_model=list[EventDefinitionResponse])
def event_registry() -> list[EventDefinitionResponse]:
    return [EventDefinitionResponse.from_definition(item) for item in EVENTS]


@router.get("/status", response_model=AnalysisStatusResponse)
def analysis_status(
    timeframe: str,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AnalysisStatusResponse:
    _validate_or_422(timeframe)
    indicator_count = session.scalar(
        select(func.count(IndicatorSnapshot.id)).where(
            IndicatorSnapshot.source == SOURCE,
            IndicatorSnapshot.symbol == settings.symbol,
            IndicatorSnapshot.timeframe == timeframe,
            IndicatorSnapshot.registry_version == REGISTRY_VERSION,
        )
    )
    event_count = session.scalar(
        select(func.count(TechnicalEvent.id)).where(
            TechnicalEvent.source == SOURCE,
            TechnicalEvent.symbol == settings.symbol,
            TechnicalEvent.timeframe == timeframe,
            TechnicalEvent.registry_version == EVENT_REGISTRY_VERSION,
        )
    )
    return AnalysisStatusResponse(
        source=SOURCE,
        symbol=settings.symbol,
        timeframe=timeframe,
        registry_version=REGISTRY_VERSION,
        indicator_snapshots=int(indicator_count or 0),
        events=int(event_count or 0),
    )


@router.get("/indicators", response_model=list[IndicatorSnapshotResponse])
def list_indicators(
    timeframe: str,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    from_time: Annotated[datetime | None, Query(alias="from")] = None,
    to_time: Annotated[datetime | None, Query(alias="to")] = None,
    keys: Annotated[list[str] | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=5000)] = 1200,
) -> list[IndicatorSnapshotResponse]:
    _validate_or_422(timeframe)
    from_utc = _require_timezone(from_time, "from")
    to_utc = _require_timezone(to_time, "to")
    _validate_range(from_utc, to_utc)
    requested_keys = _validate_indicator_keys(keys)

    rows = IndicatorRepository(session).query(
        source=SOURCE,
        symbol=settings.symbol,
        timeframe=timeframe,
        registry_version=REGISTRY_VERSION,
        from_time=from_utc,
        to_time=to_utc,
        limit=limit,
    )
    return [
        IndicatorSnapshotResponse(
            source=row.source,
            symbol=row.symbol,
            timeframe=row.timeframe,
            open_time=row.open_time,
            registry_version=row.registry_version,
            candle_provenance=row.candle_provenance,
            values=(
                row.values
                if requested_keys is None
                else {key: row.values.get(key) for key in requested_keys}
            ),
        )
        for row in rows
    ]


@router.get("/events", response_model=list[TechnicalEventResponse])
def list_events(
    timeframe: str,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    from_time: Annotated[datetime | None, Query(alias="from")] = None,
    to_time: Annotated[datetime | None, Query(alias="to")] = None,
    event_types: Annotated[list[str] | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=10_000)] = 5000,
) -> list[TechnicalEventResponse]:
    _validate_or_422(timeframe)
    from_utc = _require_timezone(from_time, "from")
    to_utc = _require_timezone(to_time, "to")
    _validate_range(from_utc, to_utc)
    requested_types = _validate_event_types(event_types)

    rows = EventRepository(session).query(
        source=SOURCE,
        symbol=settings.symbol,
        timeframe=timeframe,
        registry_version=EVENT_REGISTRY_VERSION,
        from_time=from_utc,
        to_time=to_utc,
        event_types=requested_types,
        limit=limit,
    )
    responses: list[TechnicalEventResponse] = []
    for row in rows:
        definition = EVENT_BY_TYPE[row.event_type]
        responses.append(
            TechnicalEventResponse(
                source=row.source,
                symbol=row.symbol,
                timeframe=row.timeframe,
                open_time=row.open_time,
                registry_version=row.registry_version,
                event_type=row.event_type,
                label=definition.label,
                family=row.family,
                direction=row.direction,
                candle_provenance=row.candle_provenance,
                marker_position=definition.marker_position,
                marker_shape=definition.marker_shape,
                marker_text=definition.marker_text,
                payload=row.payload,
            )
        )
    return responses


def _validate_indicator_keys(keys: list[str] | None) -> list[str] | None:
    if keys is None:
        return None
    unknown = sorted(set(keys) - set(INDICATOR_BY_KEY))
    if unknown:
        raise HTTPException(status_code=422, detail=f"Unknown indicator keys: {', '.join(unknown)}")
    return keys


def _validate_event_types(event_types: list[str] | None) -> list[str] | None:
    if event_types is None:
        return None
    unknown = sorted(set(event_types) - set(EVENT_BY_TYPE))
    if unknown:
        raise HTTPException(status_code=422, detail=f"Unknown event types: {', '.join(unknown)}")
    return event_types


def _validate_or_422(timeframe: str) -> None:
    try:
        validate_timeframe(timeframe)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def _require_timezone(value: datetime | None, field: str) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        raise HTTPException(status_code=422, detail=f"'{field}' timestamp must include a timezone")
    return value.astimezone(UTC)


def _validate_range(from_time: datetime | None, to_time: datetime | None) -> None:
    if from_time is not None and to_time is not None and from_time > to_time:
        raise HTTPException(status_code=422, detail="'from' must be before or equal to 'to'")
