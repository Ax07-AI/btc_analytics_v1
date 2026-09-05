from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.indicators.repository import IndicatorRepository
from app.market_data.binance import SOURCE
from app.patterns.engine import detect_patterns, detect_pivots
from app.patterns.registry import (
    PATTERN_REGISTRY_VERSION,
    PIVOT_LEFT_BARS,
    PIVOT_RIGHT_BARS,
)
from app.patterns.repository import PatternRepository


@dataclass(frozen=True, slots=True)
class PatternBuildResult:
    symbol: str
    timeframe: str
    registry_version: str
    pivots: int
    patterns: int
    transitions: int
    forming: int
    confirmed: int
    failed: int
    invalidated: int


class PatternBuildService:
    def __init__(self, *, session: Session, symbol: str) -> None:
        self.session = session
        self.symbol = symbol
        self.repository = PatternRepository(session)

    def rebuild(self, *, timeframe: str) -> PatternBuildResult:
        candles = list(
            IndicatorRepository(self.session).closed_candles(
                source=SOURCE,
                symbol=self.symbol,
                timeframe=timeframe,
            )
        )
        pivots = detect_pivots(
            candles,
            left=PIVOT_LEFT_BARS,
            right=PIVOT_RIGHT_BARS,
        )
        patterns = detect_patterns(candles, pivots)
        self.repository.delete_registry(
            source=SOURCE,
            symbol=self.symbol,
            timeframe=timeframe,
            registry_version=PATTERN_REGISTRY_VERSION,
        )
        self.repository.insert_pivots(
            pivots,
            source=SOURCE,
            symbol=self.symbol,
            timeframe=timeframe,
            registry_version=PATTERN_REGISTRY_VERSION,
        )
        self.repository.insert_patterns(
            patterns,
            source=SOURCE,
            symbol=self.symbol,
            timeframe=timeframe,
            registry_version=PATTERN_REGISTRY_VERSION,
        )
        self.session.commit()
        counts = {
            status: sum(item.status == status for item in patterns)
            for status in ("forming", "confirmed", "failed", "invalidated")
        }
        return PatternBuildResult(
            symbol=self.symbol,
            timeframe=timeframe,
            registry_version=PATTERN_REGISTRY_VERSION,
            pivots=len(pivots),
            patterns=len(patterns),
            transitions=sum(len(item.transitions) for item in patterns),
            forming=counts["forming"],
            confirmed=counts["confirmed"],
            failed=counts["failed"],
            invalidated=counts["invalidated"],
        )
