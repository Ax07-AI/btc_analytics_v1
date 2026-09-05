from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import Select, delete, select
from sqlalchemy.orm import Session

from app.patterns.domain import PatternOccurrence, PivotPoint
from app.patterns.models import ChartPattern, PatternTransition, PricePivot


class PatternRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def delete_registry(
        self,
        *,
        source: str,
        symbol: str,
        timeframe: str,
        registry_version: str,
    ) -> None:
        self.session.execute(
            delete(PatternTransition).where(
                PatternTransition.source == source,
                PatternTransition.symbol == symbol,
                PatternTransition.timeframe == timeframe,
                PatternTransition.registry_version == registry_version,
            )
        )
        self.session.execute(
            delete(ChartPattern).where(
                ChartPattern.source == source,
                ChartPattern.symbol == symbol,
                ChartPattern.timeframe == timeframe,
                ChartPattern.registry_version == registry_version,
            )
        )
        self.session.execute(
            delete(PricePivot).where(
                PricePivot.source == source,
                PricePivot.symbol == symbol,
                PricePivot.timeframe == timeframe,
                PricePivot.registry_version == registry_version,
            )
        )
        self.session.flush()

    def insert_pivots(
        self,
        pivots: Sequence[PivotPoint],
        *,
        source: str,
        symbol: str,
        timeframe: str,
        registry_version: str,
    ) -> None:
        if not pivots:
            return
        now = datetime.now(UTC)
        self.session.add_all(
            [
                PricePivot(
                    source=source,
                    symbol=symbol,
                    timeframe=timeframe,
                    registry_version=registry_version,
                    kind=pivot.kind,
                    pivot_time=pivot.pivot_time,
                    confirmed_at=pivot.confirmed_at,
                    price=pivot.price,
                    candle_provenance=pivot.candle_provenance,
                    candle_index=pivot.candle_index,
                    created_at=now,
                )
                for pivot in pivots
            ]
        )
        self.session.flush()

    def insert_patterns(
        self,
        patterns: Sequence[PatternOccurrence],
        *,
        source: str,
        symbol: str,
        timeframe: str,
        registry_version: str,
    ) -> None:
        if not patterns:
            return
        now = datetime.now(UTC)
        pattern_rows: list[ChartPattern] = []
        transition_rows: list[PatternTransition] = []
        for pattern in patterns:
            pattern_rows.append(
                ChartPattern(
                    source=source,
                    symbol=symbol,
                    timeframe=timeframe,
                    registry_version=registry_version,
                    pattern_key=pattern.pattern_key,
                    pattern_type=pattern.pattern_type,
                    family=pattern.family,
                    direction=pattern.direction,
                    status=pattern.status,
                    start_time=pattern.start_time,
                    detected_at=pattern.detected_at,
                    end_time=pattern.end_time,
                    confirmed_at=pattern.confirmed_at,
                    failed_at=pattern.failed_at,
                    invalidated_at=pattern.invalidated_at,
                    breakout_level=pattern.breakout_level,
                    candle_provenance=pattern.candle_provenance,
                    points=pattern.points,
                    segments=pattern.segments,
                    metadata_json=pattern.metadata,
                    created_at=now,
                )
            )
            transition_rows.extend(
                PatternTransition(
                    source=source,
                    symbol=symbol,
                    timeframe=timeframe,
                    registry_version=registry_version,
                    pattern_key=pattern.pattern_key,
                    pattern_type=pattern.pattern_type,
                    status=transition.status,
                    occurred_at=transition.occurred_at,
                    candle_provenance=transition.candle_provenance,
                    payload=transition.payload,
                    created_at=now,
                )
                for transition in pattern.transitions
            )
        self.session.add_all(pattern_rows)
        self.session.add_all(transition_rows)
        self.session.flush()

    def query_patterns(
        self,
        *,
        source: str,
        symbol: str,
        timeframe: str,
        registry_version: str,
        from_time: datetime | None,
        to_time: datetime | None,
        pattern_types: list[str] | None,
        statuses: list[str] | None,
        limit: int,
    ) -> list[ChartPattern]:
        statement: Select[tuple[ChartPattern]] = select(ChartPattern).where(
            ChartPattern.source == source,
            ChartPattern.symbol == symbol,
            ChartPattern.timeframe == timeframe,
            ChartPattern.registry_version == registry_version,
        )
        if from_time is not None:
            statement = statement.where(ChartPattern.end_time >= from_time)
        if to_time is not None:
            statement = statement.where(ChartPattern.start_time <= to_time)
        if pattern_types:
            statement = statement.where(ChartPattern.pattern_type.in_(pattern_types))
        if statuses:
            statement = statement.where(ChartPattern.status.in_(statuses))
        statement = statement.order_by(ChartPattern.detected_at.asc()).limit(limit)
        return list(self.session.scalars(statement))

    def query_pivots(
        self,
        *,
        source: str,
        symbol: str,
        timeframe: str,
        registry_version: str,
        from_time: datetime | None,
        to_time: datetime | None,
        limit: int,
    ) -> list[PricePivot]:
        statement: Select[tuple[PricePivot]] = select(PricePivot).where(
            PricePivot.source == source,
            PricePivot.symbol == symbol,
            PricePivot.timeframe == timeframe,
            PricePivot.registry_version == registry_version,
        )
        if from_time is not None:
            statement = statement.where(PricePivot.pivot_time >= from_time)
        if to_time is not None:
            statement = statement.where(PricePivot.pivot_time <= to_time)
        statement = statement.order_by(PricePivot.pivot_time.asc()).limit(limit)
        return list(self.session.scalars(statement))

    def query_transitions(
        self,
        *,
        source: str,
        symbol: str,
        timeframe: str,
        registry_version: str,
        from_time: datetime | None,
        to_time: datetime | None,
        pattern_types: list[str] | None,
        statuses: list[str] | None,
        limit: int,
    ) -> list[PatternTransition]:
        statement: Select[tuple[PatternTransition]] = select(PatternTransition).where(
            PatternTransition.source == source,
            PatternTransition.symbol == symbol,
            PatternTransition.timeframe == timeframe,
            PatternTransition.registry_version == registry_version,
        )
        if from_time is not None:
            statement = statement.where(PatternTransition.occurred_at >= from_time)
        if to_time is not None:
            statement = statement.where(PatternTransition.occurred_at <= to_time)
        if pattern_types:
            statement = statement.where(
                PatternTransition.pattern_type.in_(pattern_types)
            )
        if statuses:
            statement = statement.where(PatternTransition.status.in_(statuses))
        statement = statement.order_by(PatternTransition.occurred_at.asc()).limit(limit)
        return list(self.session.scalars(statement))
