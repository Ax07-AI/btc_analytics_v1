from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.events.domain import EventOccurrence
from app.events.engine import detect_events
from app.events.registry import EVENT_REGISTRY_VERSION
from app.events.repository import EventRepository
from app.indicators.domain import IndicatorPoint
from app.indicators.engine import compute_indicator_rows
from app.indicators.registry import REGISTRY_VERSION
from app.indicators.repository import IndicatorRepository
from app.market_data.binance import SOURCE
from app.market_data.models import Candle

BATCH_SIZE = 2_000


@dataclass(frozen=True, slots=True)
class AnalysisBuildResult:
    symbol: str
    timeframe: str
    registry_version: str
    indicator_snapshots: int
    events: int


class AnalysisBuildService:
    def __init__(self, *, session: Session, symbol: str) -> None:
        self.session = session
        self.symbol = symbol
        self.indicators = IndicatorRepository(session)
        self.events = EventRepository(session)

    def rebuild(self, *, timeframe: str) -> AnalysisBuildResult:
        self.events.delete_registry(
            source=SOURCE,
            symbol=self.symbol,
            timeframe=timeframe,
            registry_version=EVENT_REGISTRY_VERSION,
        )
        self.indicators.delete_registry(
            source=SOURCE,
            symbol=self.symbol,
            timeframe=timeframe,
            registry_version=REGISTRY_VERSION,
        )

        point_batch: list[IndicatorPoint] = []
        event_batch: list[EventOccurrence] = []
        point_count = 0
        event_count = 0
        previous_candle: Candle | None = None
        previous_point: IndicatorPoint | None = None

        rows = compute_indicator_rows(
            self.indicators.closed_candles(
                source=SOURCE,
                symbol=self.symbol,
                timeframe=timeframe,
            )
        )
        for candle, point in rows:
            point_batch.append(point)
            detected = list(detect_events(candle, point, previous_candle, previous_point))
            event_batch.extend(detected)
            point_count += 1
            event_count += len(detected)
            previous_candle = candle
            previous_point = point

            if len(point_batch) >= BATCH_SIZE:
                self.indicators.insert_points(point_batch, registry_version=REGISTRY_VERSION)
                point_batch.clear()
            if len(event_batch) >= BATCH_SIZE:
                self.events.insert_events(event_batch, registry_version=EVENT_REGISTRY_VERSION)
                event_batch.clear()

        self.indicators.insert_points(point_batch, registry_version=REGISTRY_VERSION)
        self.events.insert_events(event_batch, registry_version=EVENT_REGISTRY_VERSION)

        return AnalysisBuildResult(
            symbol=self.symbol,
            timeframe=timeframe,
            registry_version=REGISTRY_VERSION,
            indicator_snapshots=point_count,
            events=event_count,
        )
