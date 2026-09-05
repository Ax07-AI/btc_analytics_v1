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
        anchor_provenance_filter: str = "all",
        saved_definition_key: str | None = None,
        saved_definition_revision: int | None = None,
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
            anchor_provenance_filter=anchor_provenance_filter,
            saved_definition_key=saved_definition_key,
            saved_definition_revision=saved_definition_revision,
            anchor_count=anchor_count,
            summary=summary,
        )
        self.session.add(row)
        self.session.flush()
        return row

    def get(self, run_key: str) -> AnalysisRun | None:
        return self.session.scalar(select(AnalysisRun).where(AnalysisRun.run_key == run_key))

    def list(
        self,
        *,
        symbol: str,
        timeframe: str | None = None,
        query_kind: str | None = None,
        saved_definition_key: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[int, list[AnalysisRun]]:
        from sqlalchemy import func

        conditions = [AnalysisRun.symbol == symbol]
        if timeframe is not None:
            conditions.append(AnalysisRun.timeframe == timeframe)
        if query_kind is not None:
            conditions.append(AnalysisRun.query_kind == query_kind)
        if saved_definition_key is not None:
            conditions.append(AnalysisRun.saved_definition_key == saved_definition_key)
        total = self.session.scalar(
            select(func.count()).select_from(AnalysisRun).where(*conditions)
        )
        rows = list(
            self.session.scalars(
                select(AnalysisRun)
                .where(*conditions)
                .order_by(AnalysisRun.created_at.desc())
                .limit(limit)
                .offset(offset)
            )
        )
        return int(total or 0), rows
