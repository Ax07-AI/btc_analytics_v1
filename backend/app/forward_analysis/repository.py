from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.events.registry import EVENT_REGISTRY_VERSION
from app.forward_analysis.models import AnalysisRun
from app.indicators.registry import REGISTRY_VERSION
from app.market_data.binance import SOURCE
from app.patterns.registry import PATTERN_REGISTRY_VERSION


class AnalysisRunRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(
        self,
        *,
        symbol: str,
        timeframe: str,
        engine_version: str,
        query_kind: str,
        definition: dict[str, object],
        horizons: list[int],
        thresholds: dict[str, float | None],
        anchor_count: int,
        summary: dict[str, object],
    ) -> AnalysisRun:
        row = AnalysisRun(
            run_key=str(uuid4()),
            source=SOURCE,
            symbol=symbol,
            timeframe=timeframe,
            engine_version=engine_version,
            query_kind=query_kind,
            definition=definition,
            horizons=horizons,
            thresholds=thresholds,
            indicator_registry_version=REGISTRY_VERSION,
            event_registry_version=EVENT_REGISTRY_VERSION,
            pattern_registry_version=PATTERN_REGISTRY_VERSION,
            anchor_count=anchor_count,
            summary=summary,
        )
        self.session.add(row)
        self.session.flush()
        return row

    def get(self, run_key: str) -> AnalysisRun | None:
        return self.session.scalar(select(AnalysisRun).where(AnalysisRun.run_key == run_key))
