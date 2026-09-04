from dataclasses import asdict
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db_session
from app.market_data.binance import SOURCE, BinanceMarketDataClient, BinanceMarketDataError
from app.market_data.domain import CandleProvenance
from app.market_data.integrity import classify_gaps, find_gaps
from app.market_data.repository import MarketDataRepository
from app.market_data.schemas import (
    CandleResponse,
    CoverageResponse,
    GapResponse,
    SyncRequest,
    SyncResponse,
    SyncResultResponse,
)
from app.market_data.service import MarketDataService
from app.market_data.timeframes import validate_timeframe

router = APIRouter(prefix="/market", tags=["market-data"])


@router.get("/timeframes", response_model=list[CoverageResponse])
def list_timeframes(
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[CoverageResponse]:
    repository = MarketDataRepository(session)
    responses: list[CoverageResponse] = []
    for timeframe in settings.configured_timeframes:
        _validate_or_422(timeframe)
        coverage = repository.coverage(source=SOURCE, symbol=settings.symbol, timeframe=timeframe)
        if coverage is None:
            responses.append(
                CoverageResponse(
                    source=SOURCE,
                    symbol=settings.symbol,
                    timeframe=timeframe,
                    configured=True,
                )
            )
            continue
        responses.append(
            CoverageResponse(
                source=coverage.source,
                symbol=coverage.symbol,
                timeframe=coverage.timeframe,
                configured=True,
                first_open_time=coverage.first_open_time,
                last_open_time=coverage.last_open_time,
                last_closed_open_time=coverage.last_closed_open_time,
                candle_count=coverage.candle_count,
                native_candle_count=coverage.native_candle_count,
                synthetic_candle_count=coverage.synthetic_candle_count,
                closed_candle_count=coverage.closed_candle_count,
                gap_count=coverage.gap_count,
                structural_gap_count=coverage.structural_gap_count,
                unexpected_gap_count=coverage.unexpected_gap_count,
                historical_complete=coverage.historical_complete,
                last_sync_at=coverage.last_sync_at,
                last_integrity_check_at=coverage.last_integrity_check_at,
            )
        )
    return responses


@router.get("/candles", response_model=list[CandleResponse])
def list_candles(
    timeframe: str,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    from_time: Annotated[datetime | None, Query(alias="from")] = None,
    to_time: Annotated[datetime | None, Query(alias="to")] = None,
    closed_only: bool = True,
    limit: Annotated[int, Query(ge=1, le=5000)] = 1000,
    provenance: Annotated[CandleProvenance | None, Query()] = None,
) -> list[CandleResponse]:
    _validate_or_422(timeframe)
    from_utc = _require_timezone(from_time, "from")
    to_utc = _require_timezone(to_time, "to")
    if from_utc is not None and to_utc is not None and from_utc > to_utc:
        raise HTTPException(status_code=422, detail="'from' must be before or equal to 'to'")

    rows = MarketDataRepository(session).candles_query(
        source=SOURCE,
        symbol=settings.symbol,
        timeframe=timeframe,
        from_time=from_utc,
        to_time=to_utc,
        closed_only=closed_only,
        limit=limit,
        provenance=provenance,
    )
    return [CandleResponse.model_validate(row) for row in rows]


@router.get("/gaps", response_model=list[GapResponse])
def list_gaps(
    timeframe: str,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[GapResponse]:
    _validate_or_422(timeframe)
    repository = MarketDataRepository(session)
    raw_gaps = find_gaps(
        repository.open_times(source=SOURCE, symbol=settings.symbol, timeframe=timeframe),
        timeframe,
    )
    gaps = classify_gaps(raw_gaps, source=SOURCE, symbol=settings.symbol)
    return [GapResponse(**asdict(gap)) for gap in gaps]


@router.post("/sync", response_model=SyncResponse)
def sync_market_data(
    payload: SyncRequest,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> SyncResponse:
    timeframes = payload.timeframes or list(settings.configured_timeframes)
    for timeframe in timeframes:
        _validate_or_422(timeframe)

    results: list[SyncResultResponse] = []
    try:
        with _client(settings) as client:
            service = MarketDataService(session=session, client=client, symbol=settings.symbol)
            for timeframe in timeframes:
                result = service.sync(timeframe=timeframe, mode=payload.mode)
                results.append(SyncResultResponse.from_result(result))
    except BinanceMarketDataError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return SyncResponse(results=results)


def _client(settings: Settings) -> BinanceMarketDataClient:
    return BinanceMarketDataClient(
        settings.binance_base_url,
        timeout_seconds=settings.binance_timeout_seconds,
        max_retries=settings.binance_max_retries,
    )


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
