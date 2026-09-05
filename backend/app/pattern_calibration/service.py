from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.indicators.repository import IndicatorRepository
from app.market_data.binance import SOURCE
from app.pattern_calibration.engine import calibrate_pattern_candidates
from app.pattern_calibration.registry import PATTERN_CALIBRATION_VERSION
from app.pattern_calibration.repository import PatternCalibrationRepository
from app.patterns.domain import PivotPoint
from app.patterns.registry import PATTERN_REGISTRY_VERSION
from app.patterns.repository import PatternRepository
from app.zigzag.registry import ZIGZAG_REGISTRY_VERSION
from app.zigzag.repository import ZigZagRepository


@dataclass(frozen=True, slots=True)
class PatternCalibrationBuildResult:
    symbol: str
    timeframe: str
    calibration_version: str
    pattern_registry_version: str
    zigzag_registry_version: str
    p5_candidates: int
    p5_accepted: int
    zigzag_candidates: int
    zigzag_accepted: int


class PatternCalibrationService:
    def __init__(self, *, session: Session, symbol: str) -> None:
        self.session = session
        self.symbol = symbol
        self.repository = PatternCalibrationRepository(session)

    def rebuild(self, *, timeframe: str) -> PatternCalibrationBuildResult:
        candles = list(
            IndicatorRepository(self.session).closed_candles(
                source=SOURCE,
                symbol=self.symbol,
                timeframe=timeframe,
            )
        )
        if not candles:
            raise ValueError(f"No closed candles available for {self.symbol} {timeframe}")

        p5_rows = PatternRepository(self.session).query_pivots(
            source=SOURCE,
            symbol=self.symbol,
            timeframe=timeframe,
            registry_version=PATTERN_REGISTRY_VERSION,
            from_time=None,
            to_time=None,
            limit=100_000,
        )
        if not p5_rows:
            raise ValueError(
                f"No P5 pivots available for {timeframe}; run patterns-build first"
            )
        zigzag_rows = ZigZagRepository(self.session).query(
            source=SOURCE,
            symbol=self.symbol,
            timeframe=timeframe,
            registry_version=ZIGZAG_REGISTRY_VERSION,
            from_time=None,
            to_time=None,
            confirmed_before=None,
            limit=100_000,
        )
        if not zigzag_rows:
            raise ValueError(
                f"No ZigZag swings available for {timeframe}; run zigzag-build first"
            )

        p5_pivots = [
            PivotPoint(
                kind=row.kind,  # type: ignore[arg-type]
                pivot_time=row.pivot_time,
                confirmed_at=row.confirmed_at,
                price=row.price,
                candle_provenance=row.candle_provenance,
                candle_index=row.candle_index,
            )
            for row in p5_rows
        ]
        zigzag_pivots = [
            PivotPoint(
                kind=row.kind,  # type: ignore[arg-type]
                pivot_time=row.pivot_time,
                confirmed_at=row.confirmed_at,
                price=row.price,
                candle_provenance=row.candle_provenance,
                candle_index=row.candle_index,
            )
            for row in zigzag_rows
        ]
        diagnostics = calibrate_pattern_candidates(
            candles,
            p5_pivots=p5_pivots,
            zigzag_pivots=zigzag_pivots,
        )
        retained_pattern_keys = {
            row.pattern_key
            for row in PatternRepository(self.session).query_patterns(
                source=SOURCE,
                symbol=self.symbol,
                timeframe=timeframe,
                registry_version=PATTERN_REGISTRY_VERSION,
                from_time=None,
                to_time=None,
                pattern_types=None,
                statuses=None,
                limit=100_000,
            )
        }
        for item in diagnostics:
            if item.pivot_source == "p5_pivots" and item.pattern_key is not None:
                retained = item.pattern_key in retained_pattern_keys
                item.metrics["retained_in_p5_registry"] = "true" if retained else "false"
                if not retained:
                    item.diagnostic_flags.append("suppressed_by_p5_deduplication")
            elif item.pivot_source == "zigzag_p7c":
                item.metrics["retained_in_p5_registry"] = "not_applicable"
        run = self.repository.replace_snapshot(
            source=SOURCE,
            symbol=self.symbol,
            timeframe=timeframe,
            calibration_version=PATTERN_CALIBRATION_VERSION,
            pattern_registry_version=PATTERN_REGISTRY_VERSION,
            zigzag_registry_version=ZIGZAG_REGISTRY_VERSION,
            diagnostics=diagnostics,
        )
        self.session.commit()
        return PatternCalibrationBuildResult(
            symbol=self.symbol,
            timeframe=timeframe,
            calibration_version=run.calibration_version,
            pattern_registry_version=run.pattern_registry_version,
            zigzag_registry_version=run.zigzag_registry_version,
            p5_candidates=run.p5_candidates,
            p5_accepted=run.p5_accepted,
            zigzag_candidates=run.zigzag_candidates,
            zigzag_accepted=run.zigzag_accepted,
        )
