from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import Select, delete, select
from sqlalchemy.orm import Session

from app.pattern_calibration.domain import CandidateDiagnostic
from app.pattern_calibration.models import PatternCalibrationRun, PatternCandidateDiagnostic


class PatternCalibrationRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def replace_snapshot(
        self,
        *,
        source: str,
        symbol: str,
        timeframe: str,
        calibration_version: str,
        pattern_registry_version: str,
        zigzag_registry_version: str,
        diagnostics: Sequence[CandidateDiagnostic],
    ) -> PatternCalibrationRun:
        self.session.execute(
            delete(PatternCandidateDiagnostic).where(
                PatternCandidateDiagnostic.source == source,
                PatternCandidateDiagnostic.symbol == symbol,
                PatternCandidateDiagnostic.timeframe == timeframe,
                PatternCandidateDiagnostic.calibration_version == calibration_version,
            )
        )
        self.session.execute(
            delete(PatternCalibrationRun).where(
                PatternCalibrationRun.source == source,
                PatternCalibrationRun.symbol == symbol,
                PatternCalibrationRun.timeframe == timeframe,
                PatternCalibrationRun.calibration_version == calibration_version,
            )
        )
        now = datetime.now(UTC)
        p5 = [item for item in diagnostics if item.pivot_source == "p5_pivots"]
        zigzag = [item for item in diagnostics if item.pivot_source == "zigzag_p7c"]
        run = PatternCalibrationRun(
            source=source,
            symbol=symbol,
            timeframe=timeframe,
            calibration_version=calibration_version,
            pattern_registry_version=pattern_registry_version,
            zigzag_registry_version=zigzag_registry_version,
            p5_candidates=len(p5),
            p5_accepted=sum(item.accepted for item in p5),
            zigzag_candidates=len(zigzag),
            zigzag_accepted=sum(item.accepted for item in zigzag),
            created_at=now,
        )
        self.session.add(run)
        self.session.add_all(
            [
                PatternCandidateDiagnostic(
                    source=source,
                    symbol=symbol,
                    timeframe=timeframe,
                    calibration_version=calibration_version,
                    candidate_key=item.candidate_key,
                    pivot_source=item.pivot_source,
                    candidate_family=item.candidate_family,
                    pattern_type=item.pattern_type,
                    accepted=item.accepted,
                    pattern_key=item.pattern_key,
                    status=item.status,
                    start_time=item.start_time,
                    end_time=item.end_time,
                    detected_at=item.detected_at,
                    rejection_reasons=item.rejection_reasons,
                    diagnostic_flags=item.diagnostic_flags,
                    metrics=item.metrics,
                    points=item.points,
                    created_at=now,
                )
                for item in diagnostics
            ]
        )
        self.session.flush()
        return run

    def get_run(
        self,
        *,
        source: str,
        symbol: str,
        timeframe: str,
        calibration_version: str,
    ) -> PatternCalibrationRun | None:
        statement: Select[tuple[PatternCalibrationRun]] = select(PatternCalibrationRun).where(
            PatternCalibrationRun.source == source,
            PatternCalibrationRun.symbol == symbol,
            PatternCalibrationRun.timeframe == timeframe,
            PatternCalibrationRun.calibration_version == calibration_version,
        )
        return self.session.scalar(statement)

    def query_candidates(
        self,
        *,
        source: str,
        symbol: str,
        timeframe: str,
        calibration_version: str,
        pivot_sources: list[str] | None,
        pattern_types: list[str] | None,
        candidate_families: list[str] | None,
        accepted: bool | None,
        limit: int,
    ) -> list[PatternCandidateDiagnostic]:
        statement: Select[tuple[PatternCandidateDiagnostic]] = select(
            PatternCandidateDiagnostic
        ).where(
            PatternCandidateDiagnostic.source == source,
            PatternCandidateDiagnostic.symbol == symbol,
            PatternCandidateDiagnostic.timeframe == timeframe,
            PatternCandidateDiagnostic.calibration_version == calibration_version,
        )
        if pivot_sources:
            statement = statement.where(
                PatternCandidateDiagnostic.pivot_source.in_(pivot_sources)
            )
        if pattern_types:
            statement = statement.where(
                PatternCandidateDiagnostic.pattern_type.in_(pattern_types)
            )
        if candidate_families:
            statement = statement.where(
                PatternCandidateDiagnostic.candidate_family.in_(candidate_families)
            )
        if accepted is not None:
            statement = statement.where(PatternCandidateDiagnostic.accepted == accepted)
        statement = statement.order_by(
            PatternCandidateDiagnostic.detected_at.asc(),
            PatternCandidateDiagnostic.pivot_source.asc(),
        ).limit(limit)
        return list(self.session.scalars(statement))
