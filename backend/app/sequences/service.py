from bisect import bisect_left
from datetime import UTC, datetime
from hashlib import sha1

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.contexts.domain import ResolvedAnchor
from app.contexts.schemas import AnchorSpec
from app.contexts.service import CONTEXT_ENGINE_VERSION, ContextResolver, _shift_bars
from app.events.models import TechnicalEvent
from app.events.registry import EVENT_BY_TYPE, EVENT_REGISTRY_VERSION
from app.market_data.binance import SOURCE
from app.market_data.models import Candle
from app.market_data.timeframes import validate_timeframe
from app.patterns.models import PatternTransition
from app.patterns.registry import PATTERN_BY_TYPE, PATTERN_REGISTRY_VERSION
from app.sequences.domain import ResolvedSequence, SequenceStepOccurrence
from app.sequences.schemas import SequenceResolveRequest

SEQUENCE_ENGINE_VERSION = CONTEXT_ENGINE_VERSION
_PATTERN_STATUSES = {"forming", "confirmed", "failed", "invalidated"}


class SequenceResolver:
    def __init__(self, session: Session, *, symbol: str) -> None:
        self.session = session
        self.symbol = symbol
        self.context_resolver = ContextResolver(session, symbol=symbol)

    def resolve(self, request: SequenceResolveRequest) -> list[ResolvedSequence]:
        validate_timeframe(request.timeframe)
        from_time = _utc(request.range.from_time)
        to_time = _utc(request.range.to_time)
        if from_time is not None and to_time is not None and from_time > to_time:
            raise ValueError("range.from must be before or equal to range.to")
        for index, step in enumerate(request.steps):
            self._validate_item(step.item)
            if index > 0 and step.within_bars is None:
                raise ValueError(f"Sequence step {index + 1} requires within_bars")

        step_rows = [
            self._step_occurrences(
                step.item,
                timeframe=request.timeframe,
                from_time=from_time,
                to_time=to_time,
            )
            for step in request.steps
        ]
        if any(not rows for rows in step_rows):
            return []

        final_rows = step_rows[-1]
        sequences: list[ResolvedSequence] = []
        for final in final_rows:
            path: list[SequenceStepOccurrence] = [final]
            current_time = final.occurred_at
            valid = True
            for step_index in range(len(request.steps) - 2, -1, -1):
                relation = request.steps[step_index + 1]
                assert relation.within_bars is not None
                candidate = _latest_before(
                    step_rows[step_index],
                    current_time,
                    timeframe=request.timeframe,
                    within_bars=relation.within_bars,
                )
                if candidate is None:
                    valid = False
                    break
                path.append(candidate)
                current_time = candidate.occurred_at
            if not valid:
                continue
            path.reverse()
            anchor = self._anchor_from_final(request.timeframe, path[-1])
            if anchor is None:
                continue
            filtered = self.context_resolver.filter_existing(
                timeframe=request.timeframe,
                anchors=[anchor],
                conditions=request.final_conditions,
            )
            if not filtered:
                continue
            sequences.append(ResolvedSequence(anchor=filtered[0], steps=tuple(path)))
            if len(sequences) >= request.max_occurrences:
                break
        return sequences

    def _step_occurrences(
        self,
        spec: AnchorSpec,
        *,
        timeframe: str,
        from_time: datetime | None,
        to_time: datetime | None,
    ) -> list[SequenceStepOccurrence]:
        if spec.kind == "event":
            assert spec.event_type is not None
            event_statement = select(TechnicalEvent).where(
                TechnicalEvent.source == SOURCE,
                TechnicalEvent.symbol == self.symbol,
                TechnicalEvent.timeframe == timeframe,
                TechnicalEvent.registry_version == EVENT_REGISTRY_VERSION,
                TechnicalEvent.event_type == spec.event_type,
            )
            if from_time is not None:
                event_statement = event_statement.where(TechnicalEvent.open_time >= from_time)
            if to_time is not None:
                event_statement = event_statement.where(TechnicalEvent.open_time <= to_time)
            event_rows = self.session.scalars(
                event_statement.order_by(TechnicalEvent.open_time.asc())
            )
            return [
                SequenceStepOccurrence(
                    step_index=0,
                    occurred_at=_as_utc(row.open_time),
                    kind="event",
                    item_type=row.event_type,
                    evidence={"family": row.family, "direction": row.direction},
                )
                for row in event_rows
            ]

        assert spec.pattern_type is not None and spec.status is not None
        pattern_statement = select(PatternTransition).where(
            PatternTransition.source == SOURCE,
            PatternTransition.symbol == self.symbol,
            PatternTransition.timeframe == timeframe,
            PatternTransition.registry_version == PATTERN_REGISTRY_VERSION,
            PatternTransition.pattern_type == spec.pattern_type,
            PatternTransition.status == spec.status,
        )
        if from_time is not None:
            pattern_statement = pattern_statement.where(PatternTransition.occurred_at >= from_time)
        if to_time is not None:
            pattern_statement = pattern_statement.where(PatternTransition.occurred_at <= to_time)
        pattern_rows = self.session.scalars(
            pattern_statement.order_by(PatternTransition.occurred_at.asc())
        )
        return [
            SequenceStepOccurrence(
                step_index=0,
                occurred_at=_as_utc(row.occurred_at),
                kind="pattern_transition",
                item_type=f"{row.pattern_type}:{row.status}",
                evidence={"pattern_key": row.pattern_key, "status": row.status},
            )
            for row in pattern_rows
        ]

    def _anchor_from_final(
        self, timeframe: str, final: SequenceStepOccurrence
    ) -> ResolvedAnchor | None:
        candle = self.session.scalar(
            select(Candle).where(
                Candle.source == SOURCE,
                Candle.symbol == self.symbol,
                Candle.timeframe == timeframe,
                Candle.open_time == final.occurred_at,
                Candle.is_closed.is_(True),
            )
        )
        if candle is None:
            return None
        raw = f"{timeframe}|sequence|{final.item_type}|{final.occurred_at.isoformat()}"
        occurrence_key = sha1(raw.encode(), usedforsecurity=False).hexdigest()[:24]
        return ResolvedAnchor(
            occurrence_key=occurrence_key,
            anchor_time=final.occurred_at,
            reference_close=float(candle.close),
            candle_provenance=candle.provenance,
            anchor_kind="sequence",
            anchor_type=final.item_type,
            anchor_evidence=final.evidence,
        )

    @staticmethod
    def _validate_item(spec: AnchorSpec) -> None:
        if spec.kind == "event":
            if spec.event_type not in EVENT_BY_TYPE:
                raise ValueError(f"Unknown event step: {spec.event_type!r}")
            return
        if spec.pattern_type not in PATTERN_BY_TYPE:
            raise ValueError(f"Unknown pattern step: {spec.pattern_type!r}")
        if spec.status not in _PATTERN_STATUSES:
            raise ValueError(f"Invalid pattern status: {spec.status!r}")


def _latest_before(
    rows: list[SequenceStepOccurrence],
    current_time: datetime,
    *,
    timeframe: str,
    within_bars: int,
) -> SequenceStepOccurrence | None:
    if not rows:
        return None
    stamps = [row.occurred_at.timestamp() for row in rows]
    index = bisect_left(stamps, current_time.timestamp()) - 1
    if index < 0:
        return None
    start = _shift_bars(current_time, timeframe, -within_bars)
    candidate = rows[index]
    if candidate.occurred_at < start:
        return None
    return candidate


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _utc(value: datetime | None) -> datetime | None:
    return _as_utc(value) if value is not None else None
