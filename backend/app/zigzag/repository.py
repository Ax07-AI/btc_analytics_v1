from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import Select, delete, select
from sqlalchemy.orm import Session

from app.zigzag.domain import ZigZagSwingPoint
from app.zigzag.models import ZigZagSwing


class ZigZagRepository:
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
            delete(ZigZagSwing).where(
                ZigZagSwing.source == source,
                ZigZagSwing.symbol == symbol,
                ZigZagSwing.timeframe == timeframe,
                ZigZagSwing.registry_version == registry_version,
            )
        )
        self.session.flush()

    def insert_swings(
        self,
        swings: Sequence[ZigZagSwingPoint],
        *,
        source: str,
        symbol: str,
        timeframe: str,
        registry_version: str,
    ) -> None:
        if not swings:
            return
        now = datetime.now(UTC)
        self.session.add_all(
            [
                ZigZagSwing(
                    source=source,
                    symbol=symbol,
                    timeframe=timeframe,
                    registry_version=registry_version,
                    kind=swing.kind,
                    pivot_time=swing.pivot_time,
                    confirmed_at=swing.confirmed_at,
                    price=swing.price,
                    atr_at_pivot=swing.atr_at_pivot,
                    reversal_threshold=swing.reversal_threshold,
                    amplitude_pct=swing.amplitude_pct,
                    amplitude_atr=swing.amplitude_atr,
                    bars_from_previous=swing.bars_from_previous,
                    candle_provenance=swing.candle_provenance,
                    confirmation_candle_provenance=swing.confirmation_candle_provenance,
                    candle_index=swing.candle_index,
                    confirmed_index=swing.confirmed_index,
                    created_at=now,
                )
                for swing in swings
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
        confirmed_before: datetime | None,
        limit: int,
    ) -> list[ZigZagSwing]:
        statement: Select[tuple[ZigZagSwing]] = select(ZigZagSwing).where(
            ZigZagSwing.source == source,
            ZigZagSwing.symbol == symbol,
            ZigZagSwing.timeframe == timeframe,
            ZigZagSwing.registry_version == registry_version,
        )
        if from_time is not None:
            statement = statement.where(ZigZagSwing.pivot_time >= from_time)
        if to_time is not None:
            statement = statement.where(ZigZagSwing.pivot_time <= to_time)
        if confirmed_before is not None:
            statement = statement.where(ZigZagSwing.confirmed_at <= confirmed_before)
        statement = statement.order_by(ZigZagSwing.pivot_time.asc()).limit(limit)
        return list(self.session.scalars(statement))
