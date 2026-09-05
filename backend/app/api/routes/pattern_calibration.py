from collections import Counter, defaultdict
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db_session
from app.market_data.binance import SOURCE
from app.market_data.timeframes import validate_timeframe
from app.pattern_calibration.models import PatternCandidateDiagnostic
from app.pattern_calibration.registry import (
    CALIBRATION_DEFINITION,
    PATTERN_CALIBRATION_VERSION,
    PIVOT_SOURCES,
)
from app.pattern_calibration.repository import PatternCalibrationRepository
from app.pattern_calibration.schemas import (
    CalibrationRegistryResponse,
    CalibrationStatusResponse,
    CalibrationSummaryEntry,
    CalibrationSummaryResponse,
    CandidateDiagnosticResponse,
)
from app.patterns.registry import PATTERN_BY_TYPE

router = APIRouter(prefix="/pattern-calibration", tags=["pattern-calibration"])
VALID_FAMILIES = {"double", "head_shoulders", "geometry"}


@router.get("/registry", response_model=CalibrationRegistryResponse)
def registry() -> CalibrationRegistryResponse:
    return CalibrationRegistryResponse.from_definition(CALIBRATION_DEFINITION)


@router.get("/status", response_model=CalibrationStatusResponse)
def status(
    timeframe: str,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CalibrationStatusResponse:
    _validate_timeframe(timeframe)
    row = PatternCalibrationRepository(session).get_run(
        source=SOURCE,
        symbol=settings.symbol,
        timeframe=timeframe,
        calibration_version=PATTERN_CALIBRATION_VERSION,
    )
    if row is None:
        raise HTTPException(
            status_code=404,
            detail=f"No calibration snapshot for {settings.symbol} {timeframe}",
        )
    return CalibrationStatusResponse(
        source=row.source,
        symbol=row.symbol,
        timeframe=row.timeframe,
        calibration_version=row.calibration_version,
        pattern_registry_version=row.pattern_registry_version,
        zigzag_registry_version=row.zigzag_registry_version,
        p5_candidates=row.p5_candidates,
        p5_accepted=row.p5_accepted,
        zigzag_candidates=row.zigzag_candidates,
        zigzag_accepted=row.zigzag_accepted,
        created_at=row.created_at,
    )


@router.get("/candidates", response_model=list[CandidateDiagnosticResponse])
def candidates(
    timeframe: str,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    pivot_sources: Annotated[list[str] | None, Query()] = None,
    pattern_types: Annotated[list[str] | None, Query()] = None,
    candidate_families: Annotated[list[str] | None, Query()] = None,
    accepted: Annotated[bool | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=20_000)] = 2_000,
) -> list[CandidateDiagnosticResponse]:
    _validate_timeframe(timeframe)
    _validate_filters(pivot_sources, pattern_types, candidate_families)
    rows = PatternCalibrationRepository(session).query_candidates(
        source=SOURCE,
        symbol=settings.symbol,
        timeframe=timeframe,
        calibration_version=PATTERN_CALIBRATION_VERSION,
        pivot_sources=pivot_sources,
        pattern_types=pattern_types,
        candidate_families=candidate_families,
        accepted=accepted,
        limit=limit,
    )
    return [
        CandidateDiagnosticResponse(
            candidate_key=row.candidate_key,
            pivot_source=row.pivot_source,
            candidate_family=row.candidate_family,
            pattern_type=row.pattern_type,
            accepted=row.accepted,
            pattern_key=row.pattern_key,
            status=row.status,
            start_time=row.start_time,
            end_time=row.end_time,
            detected_at=row.detected_at,
            rejection_reasons=row.rejection_reasons,
            primary_rejection_reason=(
                row.rejection_reasons[0] if row.rejection_reasons else None
            ),
            diagnostic_flags=row.diagnostic_flags,
            metrics=row.metrics,
            points=row.points,
        )
        for row in rows
    ]


@router.get("/summary", response_model=CalibrationSummaryResponse)
def summary(
    timeframe: str,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CalibrationSummaryResponse:
    _validate_timeframe(timeframe)
    rows = PatternCalibrationRepository(session).query_candidates(
        source=SOURCE,
        symbol=settings.symbol,
        timeframe=timeframe,
        calibration_version=PATTERN_CALIBRATION_VERSION,
        pivot_sources=None,
        pattern_types=None,
        candidate_families=None,
        accepted=None,
        limit=100_000,
    )
    grouped: dict[tuple[str, str], list[PatternCandidateDiagnostic]] = defaultdict(list)
    for row in rows:
        grouped[(row.pivot_source, row.pattern_type)].append(row)

    entries: list[CalibrationSummaryEntry] = []
    for (pivot_source, pattern_type), group in sorted(grouped.items()):
        accepted_count = sum(item.accepted for item in group)
        reason_counts: Counter[str] = Counter()
        for item in group:
            reason_counts.update(item.rejection_reasons)
        total = len(group)
        entries.append(
            CalibrationSummaryEntry(
                pivot_source=pivot_source,
                pattern_type=pattern_type,
                candidates=total,
                accepted=accepted_count,
                rejected=total - accepted_count,
                acceptance_rate=accepted_count / total if total else 0.0,
                rejection_reasons=dict(sorted(reason_counts.items())),
            )
        )
    return CalibrationSummaryResponse(
        symbol=settings.symbol,
        timeframe=timeframe,
        calibration_version=PATTERN_CALIBRATION_VERSION,
        entries=entries,
    )


def _validate_timeframe(value: str) -> None:
    try:
        validate_timeframe(value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def _validate_filters(
    pivot_sources: list[str] | None,
    pattern_types: list[str] | None,
    candidate_families: list[str] | None,
) -> None:
    if pivot_sources:
        unknown = sorted(set(pivot_sources) - set(PIVOT_SOURCES))
        if unknown:
            raise HTTPException(
                status_code=422,
                detail=f"Unknown pivot sources: {', '.join(unknown)}",
            )
    if pattern_types:
        allowed = set(PATTERN_BY_TYPE) | {"geometry_unclassified"}
        unknown = sorted(set(pattern_types) - allowed)
        if unknown:
            raise HTTPException(
                status_code=422,
                detail=f"Unknown pattern types: {', '.join(unknown)}",
            )
    if candidate_families:
        unknown = sorted(set(candidate_families) - VALID_FAMILIES)
        if unknown:
            raise HTTPException(
                status_code=422,
                detail=f"Unknown candidate families: {', '.join(unknown)}",
            )
