from bisect import bisect_right
from datetime import UTC, datetime
from hashlib import sha1
from typing import cast

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.contexts.domain import EvidenceValue, ResolvedAnchor
from app.contexts.schemas import AnchorSpec, ConditionSpec, ContextResolveRequest
from app.events.models import TechnicalEvent
from app.events.registry import EVENT_BY_TYPE, EVENT_REGISTRY_VERSION
from app.indicators.models import IndicatorSnapshot
from app.indicators.registry import INDICATOR_BY_KEY, REGISTRY_VERSION
from app.market_data.binance import SOURCE
from app.market_data.models import Candle
from app.market_data.timeframes import validate_timeframe
from app.patterns.models import ChartPattern, PatternTransition
from app.patterns.registry import PATTERN_BY_TYPE, PATTERN_REGISTRY_VERSION

CONTEXT_ENGINE_VERSION = "p6.v1"
_PATTERN_STATUSES = {"forming", "confirmed", "failed", "invalidated"}


class ContextResolver:
    def __init__(self, session: Session, *, symbol: str) -> None:
        self.session = session
        self.symbol = symbol

    def resolve(self, request: ContextResolveRequest) -> list[ResolvedAnchor]:
        validate_timeframe(request.timeframe)
        self._validate_anchor(request.anchor)
        for condition in request.conditions:
            self._validate_condition(condition)

        from_time = _utc(request.range.from_time)
        to_time = _utc(request.range.to_time)
        if from_time is not None and to_time is not None and from_time > to_time:
            raise ValueError("range.from must be before or equal to range.to")

        candidates = self._anchor_candidates(
            request.anchor,
            timeframe=request.timeframe,
            from_time=from_time,
            to_time=to_time,
            limit=request.max_occurrences,
        )
        if not candidates:
            return []

        times = [item[0] for item in candidates]
        candles = self._candles_by_time(request.timeframe, times)
        indicator_rows = self._indicator_rows(request.timeframe, times)
        event_windows = self._event_windows(request, times)
        pattern_windows = self._pattern_windows(request, times)

        resolved: list[ResolvedAnchor] = []
        for anchor_time, anchor_type, anchor_evidence in candidates:
            candle = candles.get(_key(anchor_time))
            if candle is None or not candle.is_closed:
                continue
            matched: list[dict[str, EvidenceValue]] = []
            if not self._conditions_match(
                request.conditions,
                anchor_time=anchor_time,
                indicator_rows=indicator_rows,
                event_windows=event_windows,
                pattern_windows=pattern_windows,
                evidence=matched,
                timeframe=request.timeframe,
            ):
                continue
            occurrence_key = _occurrence_key(
                request.timeframe,
                request.anchor.kind,
                anchor_type,
                anchor_time,
            )
            resolved.append(
                ResolvedAnchor(
                    occurrence_key=occurrence_key,
                    anchor_time=_as_utc(anchor_time),
                    reference_close=float(candle.close),
                    candle_provenance=candle.provenance,
                    anchor_kind=request.anchor.kind,
                    anchor_type=anchor_type,
                    anchor_evidence=anchor_evidence,
                    matched_conditions=tuple(matched),
                )
            )
        return resolved

    def filter_existing(
        self,
        *,
        timeframe: str,
        anchors: list[ResolvedAnchor],
        conditions: list[ConditionSpec],
    ) -> list[ResolvedAnchor]:
        if not anchors or not conditions:
            return anchors
        for condition in conditions:
            self._validate_condition(condition)
        times = [item.anchor_time for item in anchors]
        indicator_rows = self._indicator_rows(timeframe, times)
        request = ContextResolveRequest(
            timeframe=timeframe,
            anchor=AnchorSpec(kind="event", event_type="ema_20_cross_50_up"),
            conditions=conditions,
        )
        event_windows = self._event_windows(request, times)
        pattern_windows = self._pattern_windows(request, times)
        filtered: list[ResolvedAnchor] = []
        for anchor in anchors:
            evidence: list[dict[str, EvidenceValue]] = []
            if not self._conditions_match(
                conditions,
                anchor_time=anchor.anchor_time,
                indicator_rows=indicator_rows,
                event_windows=event_windows,
                pattern_windows=pattern_windows,
                evidence=evidence,
                timeframe=timeframe,
            ):
                continue
            filtered.append(
                ResolvedAnchor(
                    occurrence_key=anchor.occurrence_key,
                    anchor_time=anchor.anchor_time,
                    reference_close=anchor.reference_close,
                    candle_provenance=anchor.candle_provenance,
                    anchor_kind=anchor.anchor_kind,
                    anchor_type=anchor.anchor_type,
                    anchor_evidence=anchor.anchor_evidence,
                    matched_conditions=anchor.matched_conditions + tuple(evidence),
                )
            )
        return filtered

    def _anchor_candidates(
        self,
        spec: AnchorSpec,
        *,
        timeframe: str,
        from_time: datetime | None,
        to_time: datetime | None,
        limit: int,
    ) -> list[tuple[datetime, str, dict[str, EvidenceValue]]]:
        if spec.kind == "event":
            assert spec.event_type is not None
            event_statement: Select[tuple[TechnicalEvent]] = select(TechnicalEvent).where(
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
                event_statement.order_by(TechnicalEvent.open_time.asc()).limit(limit)
            )
            return [
                (
                    row.open_time,
                    row.event_type,
                    {
                        "event_type": row.event_type,
                        "family": row.family,
                        "direction": row.direction,
                    },
                )
                for row in event_rows
            ]

        assert spec.pattern_type is not None and spec.status is not None
        pattern_statement: Select[tuple[PatternTransition]] = select(PatternTransition).where(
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
            pattern_statement.order_by(PatternTransition.occurred_at.asc()).limit(limit)
        )
        return [
            (
                row.occurred_at,
                f"{row.pattern_type}:{row.status}",
                {
                    "pattern_type": row.pattern_type,
                    "status": row.status,
                    "pattern_key": row.pattern_key,
                },
            )
            for row in pattern_rows
        ]

    def _candles_by_time(self, timeframe: str, times: list[datetime]) -> dict[datetime, Candle]:
        if not times:
            return {}
        rows = self.session.scalars(
            select(Candle).where(
                Candle.source == SOURCE,
                Candle.symbol == self.symbol,
                Candle.timeframe == timeframe,
                Candle.open_time.in_(times),
            )
        )
        return {_key(row.open_time): row for row in rows}

    def _indicator_rows(
        self, timeframe: str, times: list[datetime]
    ) -> dict[datetime, IndicatorSnapshot]:
        if not times:
            return {}
        rows = self.session.scalars(
            select(IndicatorSnapshot).where(
                IndicatorSnapshot.source == SOURCE,
                IndicatorSnapshot.symbol == self.symbol,
                IndicatorSnapshot.timeframe == timeframe,
                IndicatorSnapshot.registry_version == REGISTRY_VERSION,
                IndicatorSnapshot.open_time.in_(times),
            )
        )
        return {_key(row.open_time): row for row in rows}

    def _event_windows(
        self,
        request: ContextResolveRequest,
        anchor_times: list[datetime],
    ) -> dict[str, list[TechnicalEvent]]:
        conditions = [item for item in request.conditions if item.kind == "event"]
        if not conditions:
            return {}
        event_types = sorted({cast(str, item.event_type) for item in conditions})
        max_lookback = max(item.within_previous_bars for item in conditions)
        start = _shift_bars(min(anchor_times), request.timeframe, -max_lookback)
        end = max(anchor_times)
        rows = self.session.scalars(
            select(TechnicalEvent)
            .where(
                TechnicalEvent.source == SOURCE,
                TechnicalEvent.symbol == self.symbol,
                TechnicalEvent.timeframe == request.timeframe,
                TechnicalEvent.registry_version == EVENT_REGISTRY_VERSION,
                TechnicalEvent.event_type.in_(event_types),
                TechnicalEvent.open_time >= start,
                TechnicalEvent.open_time <= end,
            )
            .order_by(TechnicalEvent.open_time.asc())
        )
        grouped: dict[str, list[TechnicalEvent]] = {event_type: [] for event_type in event_types}
        for row in rows:
            grouped[row.event_type].append(row)
        return grouped

    def _pattern_windows(
        self,
        request: ContextResolveRequest,
        anchor_times: list[datetime],
    ) -> dict[tuple[str, str], list[tuple[PatternTransition, float | None]]]:
        conditions = [item for item in request.conditions if item.kind == "pattern_transition"]
        if not conditions:
            return {}
        pattern_types = sorted({cast(str, item.pattern_type) for item in conditions})
        statuses = sorted({cast(str, item.status) for item in conditions})
        max_lookback = max(item.within_previous_bars for item in conditions)
        start = _shift_bars(min(anchor_times), request.timeframe, -max_lookback)
        end = max(anchor_times)
        rows = list(
            self.session.scalars(
                select(PatternTransition)
                .where(
                    PatternTransition.source == SOURCE,
                    PatternTransition.symbol == self.symbol,
                    PatternTransition.timeframe == request.timeframe,
                    PatternTransition.registry_version == PATTERN_REGISTRY_VERSION,
                    PatternTransition.pattern_type.in_(pattern_types),
                    PatternTransition.status.in_(statuses),
                    PatternTransition.occurred_at >= start,
                    PatternTransition.occurred_at <= end,
                )
                .order_by(PatternTransition.occurred_at.asc())
            )
        )
        keys = {row.pattern_key for row in rows}
        quality: dict[str, float | None] = {}
        if keys:
            patterns = self.session.scalars(
                select(ChartPattern).where(
                    ChartPattern.source == SOURCE,
                    ChartPattern.symbol == self.symbol,
                    ChartPattern.timeframe == request.timeframe,
                    ChartPattern.registry_version == PATTERN_REGISTRY_VERSION,
                    ChartPattern.pattern_key.in_(keys),
                )
            )
            for pattern in patterns:
                raw = pattern.metadata_json.get("quality_score")
                quality[pattern.pattern_key] = (
                    float(raw) if isinstance(raw, (int, float)) else None
                )
        grouped: dict[tuple[str, str], list[tuple[PatternTransition, float | None]]] = {}
        for transition in rows:
            grouped.setdefault((transition.pattern_type, transition.status), []).append(
                (transition, quality.get(transition.pattern_key))
            )
        return grouped

    def _conditions_match(
        self,
        conditions: list[ConditionSpec],
        *,
        anchor_time: datetime,
        indicator_rows: dict[datetime, IndicatorSnapshot],
        event_windows: dict[str, list[TechnicalEvent]],
        pattern_windows: dict[tuple[str, str], list[tuple[PatternTransition, float | None]]],
        evidence: list[dict[str, EvidenceValue]],
        timeframe: str,
    ) -> bool:
        for condition in conditions:
            if condition.kind == "indicator":
                row = indicator_rows.get(_key(anchor_time))
                if row is None or condition.indicator_key is None:
                    return False
                raw = row.values.get(condition.indicator_key)
                if raw is None or not _indicator_match(float(raw), condition):
                    return False
                evidence.append(
                    {
                        "kind": "indicator",
                        "key": condition.indicator_key,
                        "matched_at": _as_utc(anchor_time).isoformat(),
                        "value": float(raw),
                    }
                )
                continue

            if condition.kind == "event":
                assert condition.event_type is not None
                event_rows = event_windows.get(condition.event_type, [])
                matched = _latest_event_in_window(
                    event_rows,
                    anchor_time,
                    condition.within_previous_bars,
                    timeframe=timeframe,
                )
                if matched is None:
                    return False
                evidence.append(
                    {
                        "kind": "event",
                        "key": condition.event_type,
                        "matched_at": _as_utc(matched.open_time).isoformat(),
                        "value": matched.direction,
                    }
                )
                continue

            assert condition.pattern_type is not None and condition.status is not None
            pattern_rows = pattern_windows.get((condition.pattern_type, condition.status), [])
            matched_pattern = _latest_pattern_in_window(
                pattern_rows,
                anchor_time,
                condition.within_previous_bars,
                min_quality_score=condition.min_quality_score,
                timeframe=timeframe,
            )
            if matched_pattern is None:
                return False
            transition, quality = matched_pattern
            evidence.append(
                {
                    "kind": "pattern_transition",
                    "key": f"{condition.pattern_type}:{condition.status}",
                    "matched_at": _as_utc(transition.occurred_at).isoformat(),
                    "value": quality,
                    "pattern_key": transition.pattern_key,
                }
            )
        return True

    @staticmethod
    def _validate_anchor(spec: AnchorSpec) -> None:
        if spec.kind == "event":
            if spec.event_type not in EVENT_BY_TYPE:
                raise ValueError(f"Unknown event anchor: {spec.event_type!r}")
            return
        if spec.pattern_type not in PATTERN_BY_TYPE:
            raise ValueError(f"Unknown pattern anchor: {spec.pattern_type!r}")
        if spec.status not in _PATTERN_STATUSES:
            raise ValueError(f"Invalid pattern status: {spec.status!r}")

    @staticmethod
    def _validate_condition(condition: ConditionSpec) -> None:
        if condition.kind == "indicator":
            if condition.indicator_key not in INDICATOR_BY_KEY:
                raise ValueError(f"Unknown indicator key: {condition.indicator_key!r}")
            if condition.op is None:
                raise ValueError("Indicator condition requires 'op'")
            if condition.op == "between":
                if condition.min_value is None or condition.max_value is None:
                    raise ValueError("between requires min_value and max_value")
                if condition.min_value > condition.max_value:
                    raise ValueError("min_value must be <= max_value")
            elif condition.value is None:
                raise ValueError(f"Indicator operator {condition.op!r} requires value")
            return
        if condition.kind == "event":
            if condition.event_type not in EVENT_BY_TYPE:
                raise ValueError(f"Unknown event condition: {condition.event_type!r}")
            return
        if condition.pattern_type not in PATTERN_BY_TYPE:
            raise ValueError(f"Unknown pattern condition: {condition.pattern_type!r}")
        if condition.status not in _PATTERN_STATUSES:
            raise ValueError(f"Invalid pattern status: {condition.status!r}")


def _indicator_match(value: float, condition: ConditionSpec) -> bool:
    assert condition.op is not None
    if condition.op == "between":
        assert condition.min_value is not None and condition.max_value is not None
        return condition.min_value <= value <= condition.max_value
    assert condition.value is not None
    if condition.op == "gt":
        return value > condition.value
    if condition.op == "gte":
        return value >= condition.value
    if condition.op == "lt":
        return value < condition.value
    if condition.op == "lte":
        return value <= condition.value
    return value == condition.value


def _latest_event_in_window(
    rows: list[TechnicalEvent],
    anchor_time: datetime,
    within_previous_bars: int,
    *,
    timeframe: str,
) -> TechnicalEvent | None:
    if not rows:
        return None
    times = [_stamp(row.open_time) for row in rows]
    index = bisect_right(times, _stamp(anchor_time)) - 1
    if index < 0:
        return None
    candidate = rows[index]
    if within_previous_bars == 0:
        return candidate if _key(candidate.open_time) == _key(anchor_time) else None
    start = _shift_bars(anchor_time, timeframe, -within_previous_bars)
    return candidate if _stamp(candidate.open_time) >= _stamp(start) else None


def _latest_pattern_in_window(
    rows: list[tuple[PatternTransition, float | None]],
    anchor_time: datetime,
    within_previous_bars: int,
    *,
    min_quality_score: float | None,
    timeframe: str,
) -> tuple[PatternTransition, float | None] | None:
    start = _shift_bars(anchor_time, timeframe, -within_previous_bars)
    for row, quality in reversed(rows):
        if _stamp(row.occurred_at) > _stamp(anchor_time):
            continue
        if within_previous_bars == 0 and _key(row.occurred_at) != _key(anchor_time):
            continue
        if within_previous_bars > 0 and _stamp(row.occurred_at) < _stamp(start):
            break
        if min_quality_score is not None and (quality is None or quality < min_quality_score):
            continue
        return row, quality
    return None


def _shift_bars(value: datetime, timeframe: str, bars: int) -> datetime:
    current = _as_utc(value)
    if bars == 0:
        return current
    fixed_seconds = {
        "1s": 1,
        "1m": 60,
        "3m": 180,
        "5m": 300,
        "15m": 900,
        "30m": 1800,
        "1h": 3600,
        "2h": 7200,
        "4h": 14400,
        "6h": 21600,
        "8h": 28800,
        "12h": 43200,
        "1d": 86400,
        "3d": 259200,
        "1w": 604800,
    }
    if timeframe in fixed_seconds:
        from datetime import timedelta

        return current + timedelta(seconds=fixed_seconds[timeframe] * bars)
    if timeframe != "1M":
        raise ValueError(f"Unsupported timeframe {timeframe!r}")
    step = 1 if bars > 0 else -1
    for _ in range(abs(bars)):
        year = current.year
        month = current.month + step
        if month == 13:
            year += 1
            month = 1
        elif month == 0:
            year -= 1
            month = 12
        current = current.replace(year=year, month=month)
    return current


def _occurrence_key(timeframe: str, kind: str, anchor_type: str, anchor_time: datetime) -> str:
    raw = f"{timeframe}|{kind}|{anchor_type}|{_as_utc(anchor_time).isoformat()}"
    return sha1(raw.encode(), usedforsecurity=False).hexdigest()[:24]


def _key(value: datetime) -> datetime:
    return _as_utc(value).replace(tzinfo=None)


def _stamp(value: datetime) -> float:
    return _as_utc(value).timestamp()


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _utc(value: datetime | None) -> datetime | None:
    return _as_utc(value) if value is not None else None
