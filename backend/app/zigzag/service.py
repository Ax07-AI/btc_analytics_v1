from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.indicators.repository import IndicatorRepository
from app.market_data.binance import SOURCE
from app.zigzag.engine import detect_zigzag_swings
from app.zigzag.registry import (
    ZIGZAG_ATR_PERIOD,
    ZIGZAG_REGISTRY_VERSION,
    ZIGZAG_REVERSAL_ATR,
)
from app.zigzag.repository import ZigZagRepository


@dataclass(frozen=True, slots=True)
class ZigZagBuildResult:
    symbol: str
    timeframe: str
    registry_version: str
    atr_period: int
    reversal_atr: float
    swings: int
    highs: int
    lows: int


class ZigZagBuildService:
    def __init__(self, *, session: Session, symbol: str) -> None:
        self.session = session
        self.symbol = symbol
        self.repository = ZigZagRepository(session)

    def rebuild(self, *, timeframe: str) -> ZigZagBuildResult:
        candles = list(
            IndicatorRepository(self.session).closed_candles(
                source=SOURCE,
                symbol=self.symbol,
                timeframe=timeframe,
            )
        )
        swings = detect_zigzag_swings(
            candles,
            atr_period=ZIGZAG_ATR_PERIOD,
            reversal_atr=ZIGZAG_REVERSAL_ATR,
        )
        self.repository.delete_registry(
            source=SOURCE,
            symbol=self.symbol,
            timeframe=timeframe,
            registry_version=ZIGZAG_REGISTRY_VERSION,
        )
        self.repository.insert_swings(
            swings,
            source=SOURCE,
            symbol=self.symbol,
            timeframe=timeframe,
            registry_version=ZIGZAG_REGISTRY_VERSION,
        )
        self.session.commit()
        return ZigZagBuildResult(
            symbol=self.symbol,
            timeframe=timeframe,
            registry_version=ZIGZAG_REGISTRY_VERSION,
            atr_period=ZIGZAG_ATR_PERIOD,
            reversal_atr=ZIGZAG_REVERSAL_ATR,
            swings=len(swings),
            highs=sum(swing.kind == "high" for swing in swings),
            lows=sum(swing.kind == "low" for swing in swings),
        )
