import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from sqlalchemy.orm import Session

from app.market_data.binance import SOURCE, BinanceMarketDataClient
from app.market_data.domain import Gap, UpsertStats
from app.market_data.integrity import classify_gaps, find_gaps, total_missing_candles
from app.market_data.repository import MarketDataRepository
from app.market_data.timeframes import milliseconds, next_open_time, validate_timeframe

LOGGER = logging.getLogger(__name__)
SyncMode = Literal["backfill", "incremental", "repair"]


@dataclass(frozen=True, slots=True)
class SyncResult:
    symbol: str
    timeframe: str
    mode: SyncMode
    pages: int
    inserted: int
    updated: int
    unchanged: int
    candle_count: int
    gap_count: int
    structural_gap_count: int
    unexpected_gap_count: int
    historical_complete: bool
    first_open_time: datetime | None
    last_open_time: datetime | None


class MarketDataService:
    def __init__(
        self,
        *,
        session: Session,
        client: BinanceMarketDataClient,
        symbol: str,
    ) -> None:
        self.session = session
        self.client = client
        self.symbol = symbol
        self.repository = MarketDataRepository(session)

    def sync(self, *, timeframe: str, mode: SyncMode) -> SyncResult:
        validate_timeframe(timeframe)
        self.client.validate_symbol(self.symbol)
        server_time = self.client.server_time_ms()

        if mode == "backfill":
            stats, pages = self._backfill(timeframe=timeframe, server_time_ms=server_time)
        elif mode == "incremental":
            stats, pages = self._incremental(timeframe=timeframe, server_time_ms=server_time)
        else:
            stats, pages = self._repair(timeframe=timeframe, server_time_ms=server_time)

        gaps = self.gaps(timeframe=timeframe)
        coverage = self.repository.refresh_coverage(
            source=SOURCE,
            symbol=self.symbol,
            timeframe=timeframe,
            gap_count=total_missing_candles(gaps),
            structural_gap_count=total_missing_candles(gaps, kind="structural"),
            unexpected_gap_count=total_missing_candles(gaps, kind="unexpected"),
        )
        self.session.commit()
        return SyncResult(
            symbol=self.symbol,
            timeframe=timeframe,
            mode=mode,
            pages=pages,
            inserted=stats.inserted,
            updated=stats.updated,
            unchanged=stats.unchanged,
            candle_count=coverage.candle_count,
            gap_count=coverage.gap_count,
            structural_gap_count=coverage.structural_gap_count,
            unexpected_gap_count=coverage.unexpected_gap_count,
            historical_complete=coverage.historical_complete,
            first_open_time=coverage.first_open_time,
            last_open_time=coverage.last_open_time,
        )

    def gaps(self, *, timeframe: str) -> list[Gap]:
        validate_timeframe(timeframe)
        raw_gaps = find_gaps(
            self.repository.open_times(source=SOURCE, symbol=self.symbol, timeframe=timeframe),
            timeframe,
        )
        return classify_gaps(raw_gaps, source=SOURCE, symbol=self.symbol)

    def _backfill(self, *, timeframe: str, server_time_ms: int) -> tuple[UpsertStats, int]:
        coverage = self.repository.get_or_create_coverage(
            source=SOURCE, symbol=self.symbol, timeframe=timeframe
        )
        if coverage.historical_complete:
            return self._incremental(timeframe=timeframe, server_time_ms=server_time_ms)

        if coverage.backfill_cursor_open_time is None:
            start_time_ms = 0
        else:
            start_time_ms = milliseconds(
                next_open_time(_as_utc(coverage.backfill_cursor_open_time), timeframe)
            )

        total = UpsertStats()
        pages = 0
        while True:
            candles = self.client.klines(
                symbol=self.symbol,
                timeframe=timeframe,
                start_time_ms=start_time_ms,
                server_time_ms=server_time_ms,
                limit=1000,
            )
            if not candles:
                coverage.historical_complete = True
                self.session.commit()
                break

            page_stats = self.repository.upsert_candles(candles)
            total = total + page_stats
            pages += 1
            last = candles[-1]
            completed = len(candles) < 1000 or milliseconds(last.close_time) >= server_time_ms
            self.repository.update_backfill_cursor(
                source=SOURCE,
                symbol=self.symbol,
                timeframe=timeframe,
                cursor_open_time=last.open_time,
                completed=completed,
            )
            self.session.commit()
            LOGGER.info(
                "market_backfill_page symbol=%s timeframe=%s page=%s inserted=%s updated=%s",
                self.symbol,
                timeframe,
                pages,
                page_stats.inserted,
                page_stats.updated,
            )
            if completed:
                break
            start_time_ms = milliseconds(next_open_time(last.open_time, timeframe))

        return total, pages

    def _incremental(
        self, *, timeframe: str, server_time_ms: int
    ) -> tuple[UpsertStats, int]:
        latest = self.repository.latest_candle(
            source=SOURCE, symbol=self.symbol, timeframe=timeframe
        )
        if latest is None:
            return self._backfill(timeframe=timeframe, server_time_ms=server_time_ms)

        start_time_ms = milliseconds(_as_utc(latest.open_time))
        total = UpsertStats()
        pages = 0
        while True:
            candles = self.client.klines(
                symbol=self.symbol,
                timeframe=timeframe,
                start_time_ms=start_time_ms,
                server_time_ms=server_time_ms,
                limit=1000,
            )
            if not candles:
                break
            page_stats = self.repository.upsert_candles(candles)
            total = total + page_stats
            pages += 1
            self.session.commit()
            last = candles[-1]
            if len(candles) < 1000 or milliseconds(last.close_time) >= server_time_ms:
                break
            start_time_ms = milliseconds(next_open_time(last.open_time, timeframe))
        return total, pages

    def _repair(self, *, timeframe: str, server_time_ms: int) -> tuple[UpsertStats, int]:
        latest = self.repository.latest_candle(
            source=SOURCE, symbol=self.symbol, timeframe=timeframe
        )
        if latest is None:
            return self._backfill(timeframe=timeframe, server_time_ms=server_time_ms)

        gaps = [gap for gap in self.gaps(timeframe=timeframe) if gap.kind == "unexpected"]
        total = UpsertStats()
        pages = 0
        for gap in gaps:
            start_time_ms = milliseconds(gap.first_missing_open_time)
            end_time_ms = milliseconds(gap.last_missing_open_time)
            while start_time_ms <= end_time_ms:
                candles = self.client.klines(
                    symbol=self.symbol,
                    timeframe=timeframe,
                    start_time_ms=start_time_ms,
                    end_time_ms=end_time_ms,
                    server_time_ms=server_time_ms,
                    limit=1000,
                )
                if not candles:
                    break
                page_stats = self.repository.upsert_candles(candles)
                total = total + page_stats
                pages += 1
                self.session.commit()
                last = candles[-1]
                next_ms = milliseconds(next_open_time(last.open_time, timeframe))
                if next_ms <= start_time_ms:
                    break
                start_time_ms = next_ms
        return total, pages


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
