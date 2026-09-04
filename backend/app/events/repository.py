from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import Select, delete, select
from sqlalchemy.orm import Session

from app.events.domain import EventOccurrence
from app.events.models import TechnicalEvent


class EventRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def delete_registry(
        self, *, source: str, symbol: str, timeframe: str, registry_version: str
    ) -> None:
        self.session.execute(
            delete(TechnicalEvent).where(
                TechnicalEvent.source == source,
                TechnicalEvent.symbol == symbol,
                TechnicalEvent.timeframe == timeframe,
                TechnicalEvent.registry_version == registry_version,
            )
        )
        self.session.flush()

    def insert_events(self, events: Sequence[EventOccurrence], *, registry_version: str) -> None:
        if not events:
            return
        now = datetime.now(UTC)
        self.session.add_all(
            [
                TechnicalEvent(
                    source=event.source,
                    symbol=event.symbol,
                    timeframe=event.timeframe,
                    open_time=event.open_time,
                    registry_version=registry_version,
                    event_type=event.event_type,
                    family=event.family,
                    direction=event.direction,
                    candle_provenance=event.candle_provenance,
                    payload=event.payload,
                    created_at=now,
                )
                for event in events
            ]
        )
        self.session.flush()

    def query(
        self,
        *,
        source: str,
        symbol: str,
        timeframe: str,
        registry_version: str,
        from_time: datetime | None,
        to_time: datetime | None,
        event_types: list[str] | None,
        limit: int,
    ) -> list[TechnicalEvent]:
        statement: Select[tuple[TechnicalEvent]] = select(TechnicalEvent).where(
            TechnicalEvent.source == source,
            TechnicalEvent.symbol == symbol,
            TechnicalEvent.timeframe == timeframe,
            TechnicalEvent.registry_version == registry_version,
        )
        if from_time is not None:
            statement = statement.where(TechnicalEvent.open_time >= from_time)
        if to_time is not None:
            statement = statement.where(TechnicalEvent.open_time <= to_time)
        if event_types:
            statement = statement.where(TechnicalEvent.event_type.in_(event_types))
        statement = statement.order_by(
            TechnicalEvent.open_time.asc(), TechnicalEvent.id.asc()
        ).limit(limit)
        return list(self.session.scalars(statement))
