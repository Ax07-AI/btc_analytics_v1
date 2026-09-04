from collections.abc import Iterator, Sequence
from datetime import UTC, datetime

from sqlalchemy import Select, delete, select
from sqlalchemy.orm import Session

from app.indicators.domain import IndicatorPoint
from app.indicators.models import IndicatorSnapshot
from app.market_data.models import Candle


class IndicatorRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def closed_candles(self, *, source: str, symbol: str, timeframe: str) -> Iterator[Candle]:
        statement = (
            select(Candle)
            .where(
                Candle.source == source,
                Candle.symbol == symbol,
                Candle.timeframe == timeframe,
                Candle.is_closed.is_(True),
            )
            .order_by(Candle.open_time.asc())
            .execution_options(yield_per=10_000)
        )
        yield from self.session.scalars(statement)

    def delete_registry(
        self, *, source: str, symbol: str, timeframe: str, registry_version: str
    ) -> None:
        self.session.execute(
            delete(IndicatorSnapshot).where(
                IndicatorSnapshot.source == source,
                IndicatorSnapshot.symbol == symbol,
                IndicatorSnapshot.timeframe == timeframe,
                IndicatorSnapshot.registry_version == registry_version,
            )
        )
        self.session.flush()

    def insert_points(self, points: Sequence[IndicatorPoint], *, registry_version: str) -> None:
        if not points:
            return
        now = datetime.now(UTC)
        self.session.add_all(
            [
                IndicatorSnapshot(
                    source=point.source,
                    symbol=point.symbol,
                    timeframe=point.timeframe,
                    open_time=point.open_time,
                    registry_version=registry_version,
                    candle_provenance=point.candle_provenance,
                    values=point.values,
                    created_at=now,
                    updated_at=now,
                )
                for point in points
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
        limit: int,
    ) -> list[IndicatorSnapshot]:
        statement: Select[tuple[IndicatorSnapshot]] = select(IndicatorSnapshot).where(
            IndicatorSnapshot.source == source,
            IndicatorSnapshot.symbol == symbol,
            IndicatorSnapshot.timeframe == timeframe,
            IndicatorSnapshot.registry_version == registry_version,
        )
        if from_time is not None:
            statement = statement.where(IndicatorSnapshot.open_time >= from_time)
        if to_time is not None:
            statement = statement.where(IndicatorSnapshot.open_time <= to_time)
        statement = statement.order_by(IndicatorSnapshot.open_time.asc()).limit(limit)
        return list(self.session.scalars(statement))

    def count(self, *, source: str, symbol: str, timeframe: str, registry_version: str) -> int:
        from sqlalchemy import func

        value = self.session.scalar(
            select(func.count(IndicatorSnapshot.id)).where(
                IndicatorSnapshot.source == source,
                IndicatorSnapshot.symbol == symbol,
                IndicatorSnapshot.timeframe == timeframe,
                IndicatorSnapshot.registry_version == registry_version,
            )
        )
        return int(value or 0)
