from dataclasses import asdict
from datetime import UTC, datetime
from typing import cast

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.contexts.domain import ResolvedAnchor
from app.contexts.service import ContextResolver
from app.forward_analysis.domain import AnchorOutcome, HorizonStatistics
from app.forward_analysis.engine import (
    FORWARD_ENGINE_VERSION,
    aggregate_outcomes,
    compute_anchor_outcomes,
)
from app.forward_analysis.repository import AnalysisRunRepository
from app.forward_analysis.schemas import ForwardAnalysisRequest, ResolvedAnchorInput
from app.market_data.binance import SOURCE
from app.market_data.models import Candle
from app.market_data.timeframes import validate_timeframe
from app.sequences.service import SequenceResolver


class ForwardAnalysisService:
    def __init__(self, session: Session, *, symbol: str) -> None:
        self.session = session
        self.symbol = symbol

    def run(
        self,
        request: ForwardAnalysisRequest,
        *,
        saved_definition_key: str | None = None,
        saved_definition_revision: int | None = None,
    ) -> tuple[
        str | None,
        str,
        list[ResolvedAnchor],
        list[AnchorOutcome],
        list[HorizonStatistics],
    ]:
        validate_timeframe(request.timeframe)
        horizons = _validate_horizons(request.horizons)
        if (request.first_hit_up_pct is None) != (request.first_hit_down_pct is None):
            raise ValueError("first-hit requires both first_hit_up_pct and first_hit_down_pct")

        query_kind, anchors, definition = self._resolve_anchors(request)
        frozen = _filter_anchor_provenance(anchors, request.anchor_provenance_filter)
        outcomes = [self._outcome(anchor, request, horizons) for anchor in frozen]
        statistics = aggregate_outcomes(outcomes, horizons)

        run_key: str | None = None
        if request.persist_run:
            row = AnalysisRunRepository(self.session).create(
                symbol=self.symbol,
                timeframe=request.timeframe,
                engine_version=FORWARD_ENGINE_VERSION,
                query_kind=query_kind,
                definition=definition,
                horizons=horizons,
                thresholds={
                    "first_hit_up_pct": request.first_hit_up_pct,
                    "first_hit_down_pct": request.first_hit_down_pct,
                },
                anchor_count=len(frozen),
                summary={"statistics": [asdict(item) for item in statistics]},
                anchor_provenance_filter=request.anchor_provenance_filter,
                saved_definition_key=saved_definition_key,
                saved_definition_revision=saved_definition_revision,
            )
            self.session.commit()
            run_key = row.run_key
        return run_key, query_kind, frozen, outcomes, statistics

    def _resolve_anchors(
        self, request: ForwardAnalysisRequest
    ) -> tuple[str, list[ResolvedAnchor], dict[str, object]]:
        sources = sum(
            value is not None
            for value in (request.context, request.sequence, request.anchors)
        )
        if sources != 1:
            raise ValueError("Provide exactly one of context, sequence or anchors")
        if request.context is not None:
            if request.context.timeframe != request.timeframe:
                raise ValueError("context timeframe must match forward timeframe")
            anchors = ContextResolver(self.session, symbol=self.symbol).resolve(request.context)
            definition = cast(
                dict[str, object],
                request.context.model_dump(mode="json", by_alias=True),
            )
            return "context", anchors, definition
        if request.sequence is not None:
            if request.sequence.timeframe != request.timeframe:
                raise ValueError("sequence timeframe must match forward timeframe")
            resolved = SequenceResolver(self.session, symbol=self.symbol).resolve(request.sequence)
            return (
                "sequence",
                [item.anchor for item in resolved],
                cast(dict[str, object], request.sequence.model_dump(mode="json", by_alias=True)),
            )
        assert request.anchors is not None
        anchors = [self._manual_anchor(item, request.timeframe) for item in request.anchors]
        return (
            "anchors",
            anchors,
            {"anchors": [item.model_dump(mode="json") for item in request.anchors]},
        )

    def _manual_anchor(self, item: ResolvedAnchorInput, timeframe: str) -> ResolvedAnchor:
        return ResolvedAnchor(
            occurrence_key=item.occurrence_key,
            anchor_time=_as_utc(item.anchor_time),
            reference_close=item.reference_close,
            candle_provenance=item.candle_provenance,
            anchor_kind=item.anchor_kind,
            anchor_type=item.anchor_type,
        )

    def _outcome(
        self,
        anchor: ResolvedAnchor,
        request: ForwardAnalysisRequest,
        horizons: list[int],
    ) -> AnchorOutcome:
        max_horizon = max(horizons)
        rows = list(
            self.session.scalars(
                select(Candle)
                .where(
                    Candle.source == SOURCE,
                    Candle.symbol == self.symbol,
                    Candle.timeframe == request.timeframe,
                    Candle.open_time >= anchor.anchor_time,
                    Candle.is_closed.is_(True),
                )
                .order_by(Candle.open_time.asc())
                .limit(max_horizon + 1)
            )
        )
        if not rows or _time_key(rows[0].open_time) != _time_key(anchor.anchor_time):
            raise ValueError(f"Anchor candle missing at {anchor.anchor_time.isoformat()}")
        return compute_anchor_outcomes(
            occurrence_key=anchor.occurrence_key,
            anchor=rows[0],
            future=rows[1:],
            horizons=horizons,
            first_hit_up_pct=request.first_hit_up_pct,
            first_hit_down_pct=request.first_hit_down_pct,
        )


def _validate_horizons(values: list[int]) -> list[int]:
    if not values:
        raise ValueError("At least one horizon is required")
    if any(value < 1 or value > 2_000 for value in values):
        raise ValueError("Horizons must be between 1 and 2000 candles")
    return sorted(set(values))


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _time_key(value: datetime) -> datetime:
    return _as_utc(value).replace(tzinfo=None)


def _filter_anchor_provenance(
    anchors: list[ResolvedAnchor], provenance_filter: str
) -> list[ResolvedAnchor]:
    if provenance_filter == "all":
        return list(anchors)
    if provenance_filter == "native_only":
        return [anchor for anchor in anchors if anchor.candle_provenance == "native"]
    if provenance_filter == "synthetic_only":
        return [
            anchor for anchor in anchors if anchor.candle_provenance == "synthetic_proxy"
        ]
    raise ValueError(f"Unsupported anchor provenance filter: {provenance_filter}")
