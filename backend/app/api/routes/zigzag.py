from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db_session
from app.market_data.binance import SOURCE
from app.market_data.timeframes import validate_timeframe
from app.zigzag.models import ZigZagSwing
from app.zigzag.registry import (
    ZIGZAG_ATR_PERIOD,
    ZIGZAG_DEFINITION,
    ZIGZAG_REGISTRY_VERSION,
    ZIGZAG_REVERSAL_ATR,
)
from app.zigzag.repository import ZigZagRepository
from app.zigzag.schemas import (
    ZigZagDefinitionResponse,
    ZigZagStatusResponse,
    ZigZagSwingResponse,
)

router = APIRouter(prefix="/zigzag", tags=["zigzag"])


@router.get("/registry", response_model=ZigZagDefinitionResponse)
def registry() -> ZigZagDefinitionResponse:
    return ZigZagDefinitionResponse.from_definition(
        ZIGZAG_DEFINITION,
        registry_version=ZIGZAG_REGISTRY_VERSION,
    )


@router.get("/status", response_model=ZigZagStatusResponse)
def status(
    timeframe: str,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ZigZagStatusResponse:
    _validate_timeframe(timeframe)
    filters = (
        ZigZagSwing.source == SOURCE,
        ZigZagSwing.symbol == settings.symbol,
        ZigZagSwing.timeframe == timeframe,
        ZigZagSwing.registry_version == ZIGZAG_REGISTRY_VERSION,
    )
    total = int(session.scalar(select(func.count(ZigZagSwing.id)).where(*filters)) or 0)
    highs = int(
        session.scalar(
            select(func.count(ZigZagSwing.id)).where(*filters, ZigZagSwing.kind == "high")
        )
        or 0
    )
    lows = int(
        session.scalar(
            select(func.count(ZigZagSwing.id)).where(*filters, ZigZagSwing.kind == "low")
        )
        or 0
    )
    first_pivot = session.scalar(select(func.min(ZigZagSwing.pivot_time)).where(*filters))
    last_pivot = session.scalar(select(func.max(ZigZagSwing.pivot_time)).where(*filters))
    last_confirmed = session.scalar(select(func.max(ZigZagSwing.confirmed_at)).where(*filters))
    return ZigZagStatusResponse(
        source=SOURCE,
        symbol=settings.symbol,
        timeframe=timeframe,
        registry_version=ZIGZAG_REGISTRY_VERSION,
        atr_period=ZIGZAG_ATR_PERIOD,
        reversal_atr=ZIGZAG_REVERSAL_ATR,
        swings=total,
        highs=highs,
        lows=lows,
        first_pivot_time=first_pivot,
        last_pivot_time=last_pivot,
        last_confirmed_at=last_confirmed,
    )


@router.get("/swings", response_model=list[ZigZagSwingResponse])
def swings(
    timeframe: str,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    from_time: Annotated[datetime | None, Query(alias="from")] = None,
    to_time: Annotated[datetime | None, Query(alias="to")] = None,
    confirmed_before: Annotated[datetime | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=10_000)] = 5_000,
) -> list[ZigZagSwingResponse]:
    _validate_timeframe(timeframe)
    rows = ZigZagRepository(session).query(
        source=SOURCE,
        symbol=settings.symbol,
        timeframe=timeframe,
        registry_version=ZIGZAG_REGISTRY_VERSION,
        from_time=_utc(from_time),
        to_time=_utc(to_time),
        confirmed_before=_utc(confirmed_before),
        limit=limit,
    )
    return [
        ZigZagSwingResponse(
            kind=row.kind,
            pivot_time=row.pivot_time,
            confirmed_at=row.confirmed_at,
            price=float(row.price),
            atr_at_pivot=float(row.atr_at_pivot),
            reversal_threshold=float(row.reversal_threshold),
            amplitude_pct=float(row.amplitude_pct) if row.amplitude_pct is not None else None,
            amplitude_atr=float(row.amplitude_atr) if row.amplitude_atr is not None else None,
            bars_from_previous=row.bars_from_previous,
            candle_provenance=row.candle_provenance,
            confirmation_candle_provenance=row.confirmation_candle_provenance,
        )
        for row in rows
    ]


def _validate_timeframe(value: str) -> None:
    try:
        validate_timeframe(value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def _utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        raise HTTPException(status_code=422, detail="Datetime filters must be timezone-aware")
    return value.astimezone(UTC)
