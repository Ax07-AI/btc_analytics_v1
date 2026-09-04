from collections.abc import Iterator, Sequence
from datetime import UTC, datetime

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.market_data.domain import CandleProvenance, MarketCandle, UpsertStats
from app.market_data.models import Candle, MarketDataCoverage


class MarketDataRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def upsert_candles(self, candles: Sequence[MarketCandle]) -> UpsertStats:
        if not candles:
            return UpsertStats()

        first = candles[0]
        open_times = [candle.open_time for candle in candles]
        statement = select(Candle).where(
            Candle.source == first.source,
            Candle.symbol == first.symbol,
            Candle.timeframe == first.timeframe,
            Candle.open_time.in_(open_times),
        )
        existing = {_time_key(row.open_time): row for row in self.session.scalars(statement)}

        inserted = 0
        updated = 0
        unchanged = 0
        now = datetime.now(UTC)
        for incoming in candles:
            row = existing.get(_time_key(incoming.open_time))
            if row is None:
                model = _to_model(incoming, now=now)
                self.session.add(model)
                existing[_time_key(incoming.open_time)] = model
                inserted += 1
                continue

            # Native Binance BTCUSDC always wins. A reconstructed continuity candle must
            # never overwrite a native candle at the same identity.
            if row.provenance == "native" and incoming.provenance != "native":
                unchanged += 1
                continue

            if _matches(row, incoming):
                unchanged += 1
                continue

            _apply(row, incoming)
            row.updated_at = now
            updated += 1

        self.session.flush()
        return UpsertStats(inserted=inserted, updated=updated, unchanged=unchanged)

    def latest_candle(self, *, source: str, symbol: str, timeframe: str) -> Candle | None:
        statement = (
            select(Candle)
            .where(
                Candle.source == source,
                Candle.symbol == symbol,
                Candle.timeframe == timeframe,
            )
            .order_by(Candle.open_time.desc())
            .limit(1)
        )
        return self.session.scalar(statement)

    def coverage(
        self, *, source: str, symbol: str, timeframe: str
    ) -> MarketDataCoverage | None:
        return self.session.scalar(
            select(MarketDataCoverage).where(
                MarketDataCoverage.source == source,
                MarketDataCoverage.symbol == symbol,
                MarketDataCoverage.timeframe == timeframe,
            )
        )

    def get_or_create_coverage(
        self, *, source: str, symbol: str, timeframe: str
    ) -> MarketDataCoverage:
        row = self.coverage(source=source, symbol=symbol, timeframe=timeframe)
        if row is not None:
            return row
        row = MarketDataCoverage(source=source, symbol=symbol, timeframe=timeframe)
        self.session.add(row)
        self.session.flush()
        return row

    def update_backfill_cursor(
        self,
        *,
        source: str,
        symbol: str,
        timeframe: str,
        cursor_open_time: datetime,
        completed: bool | None = None,
    ) -> None:
        row = self.get_or_create_coverage(source=source, symbol=symbol, timeframe=timeframe)
        row.backfill_cursor_open_time = cursor_open_time
        row.last_sync_at = datetime.now(UTC)
        if completed is not None:
            row.historical_complete = completed
        row.updated_at = datetime.now(UTC)
        self.session.flush()

    def refresh_coverage(
        self,
        *,
        source: str,
        symbol: str,
        timeframe: str,
        gap_count: int,
        structural_gap_count: int,
        unexpected_gap_count: int,
        integrity_checked: bool = True,
    ) -> MarketDataCoverage:
        filters = (
            Candle.source == source,
            Candle.symbol == symbol,
            Candle.timeframe == timeframe,
        )
        aggregate = self.session.execute(
            select(
                func.min(Candle.open_time),
                func.max(Candle.open_time),
                func.count(Candle.id),
                func.count(Candle.id).filter(Candle.provenance == "native"),
                func.count(Candle.id).filter(Candle.provenance == "synthetic_proxy"),
                func.count(Candle.id).filter(Candle.is_closed.is_(True)),
                func.max(Candle.open_time).filter(Candle.is_closed.is_(True)),
            ).where(*filters)
        ).one()

        row = self.get_or_create_coverage(source=source, symbol=symbol, timeframe=timeframe)
        row.first_open_time = aggregate[0]
        row.last_open_time = aggregate[1]
        row.candle_count = int(aggregate[2] or 0)
        row.native_candle_count = int(aggregate[3] or 0)
        row.synthetic_candle_count = int(aggregate[4] or 0)
        row.closed_candle_count = int(aggregate[5] or 0)
        row.last_closed_open_time = aggregate[6]
        row.gap_count = gap_count
        row.structural_gap_count = structural_gap_count
        row.unexpected_gap_count = unexpected_gap_count
        now = datetime.now(UTC)
        row.last_sync_at = now
        if integrity_checked:
            row.last_integrity_check_at = now
        row.updated_at = now
        self.session.flush()
        return row

    def open_times(self, *, source: str, symbol: str, timeframe: str) -> Iterator[datetime]:
        statement = (
            select(Candle.open_time)
            .where(
                Candle.source == source,
                Candle.symbol == symbol,
                Candle.timeframe == timeframe,
            )
            .order_by(Candle.open_time.asc())
        )
        for value in self.session.scalars(statement).yield_per(10_000):
            yield _as_utc(value)

    def candles_query(
        self,
        *,
        source: str,
        symbol: str,
        timeframe: str,
        from_time: datetime | None,
        to_time: datetime | None,
        closed_only: bool,
        limit: int,
        provenance: CandleProvenance | None = None,
    ) -> list[Candle]:
        statement: Select[tuple[Candle]] = select(Candle).where(
            Candle.source == source,
            Candle.symbol == symbol,
            Candle.timeframe == timeframe,
        )
        if from_time is not None:
            statement = statement.where(Candle.open_time >= from_time)
        if to_time is not None:
            statement = statement.where(Candle.open_time <= to_time)
        if closed_only:
            statement = statement.where(Candle.is_closed.is_(True))
        if provenance is not None:
            statement = statement.where(Candle.provenance == provenance)
        statement = statement.order_by(Candle.open_time.asc()).limit(limit)
        return list(self.session.scalars(statement))


def _to_model(candle: MarketCandle, *, now: datetime) -> Candle:
    return Candle(
        source=candle.source,
        symbol=candle.symbol,
        timeframe=candle.timeframe,
        open_time=candle.open_time,
        close_time=candle.close_time,
        open=candle.open,
        high=candle.high,
        low=candle.low,
        close=candle.close,
        volume=candle.volume,
        quote_volume=candle.quote_volume,
        trade_count=candle.trade_count,
        taker_buy_base_volume=candle.taker_buy_base_volume,
        taker_buy_quote_volume=candle.taker_buy_quote_volume,
        is_closed=candle.is_closed,
        provenance=candle.provenance,
        source_symbol=candle.source_symbol,
        provenance_note=candle.provenance_note,
        created_at=now,
        updated_at=now,
    )


def _matches(row: Candle, candle: MarketCandle) -> bool:
    return (
        _time_key(row.close_time) == _time_key(candle.close_time)
        and row.open == candle.open
        and row.high == candle.high
        and row.low == candle.low
        and row.close == candle.close
        and row.volume == candle.volume
        and row.quote_volume == candle.quote_volume
        and row.trade_count == candle.trade_count
        and row.taker_buy_base_volume == candle.taker_buy_base_volume
        and row.taker_buy_quote_volume == candle.taker_buy_quote_volume
        and row.is_closed == candle.is_closed
        and row.provenance == candle.provenance
        and row.source_symbol == candle.source_symbol
        and row.provenance_note == candle.provenance_note
    )


def _apply(row: Candle, candle: MarketCandle) -> None:
    row.close_time = candle.close_time
    row.open = candle.open
    row.high = candle.high
    row.low = candle.low
    row.close = candle.close
    row.volume = candle.volume
    row.quote_volume = candle.quote_volume
    row.trade_count = candle.trade_count
    row.taker_buy_base_volume = candle.taker_buy_base_volume
    row.taker_buy_quote_volume = candle.taker_buy_quote_volume
    row.is_closed = candle.is_closed
    row.provenance = candle.provenance
    row.source_symbol = candle.source_symbol
    row.provenance_note = candle.provenance_note


def _time_key(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(UTC).replace(tzinfo=None)


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
