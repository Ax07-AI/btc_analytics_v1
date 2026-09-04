import logging
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.market_data.binance import SOURCE
from app.market_data.domain import Gap, MarketCandle, UpsertStats
from app.market_data.integrity import classify_gaps, find_gaps, total_missing_candles
from app.market_data.repository import MarketDataRepository
from app.market_data.timeframes import validate_timeframe
from app.market_data.vision import BinanceVisionArchiveClient

LOGGER = logging.getLogger(__name__)
PROXY_SYMBOL = "BTCBUSD"
PROVENANCE_NOTE = (
    "BTCBUSD used as a BTCUSDC continuity proxy during Binance's USDC/BUSD "
    "1:1 auto-conversion period; price and activity are proxy-market data, "
    "not native BTCUSDC trades"
)


@dataclass(frozen=True, slots=True)
class ContinuityResult:
    symbol: str
    timeframe: str
    proxy_symbol: str
    archives_read: int
    inserted: int
    updated: int
    unchanged: int
    synthetic_candle_count: int
    gap_count: int
    structural_gap_count: int
    unexpected_gap_count: int


class MarketContinuityService:
    def __init__(
        self,
        *,
        session: Session,
        archive_client: BinanceVisionArchiveClient,
        symbol: str,
    ) -> None:
        if symbol != "BTCUSDC":
            raise ValueError("P2.2 continuity reconstruction is currently defined only for BTCUSDC")
        self.session = session
        self.archive_client = archive_client
        self.symbol = symbol
        self.repository = MarketDataRepository(session)

    def fill(self, *, timeframe: str) -> ContinuityResult:
        validate_timeframe(timeframe)
        gaps = [gap for gap in self._gaps(timeframe) if gap.kind == "structural"]
        total = UpsertStats()
        archives_read = 0
        for gap in gaps:
            months = _months_covering(
                gap.first_missing_open_time, gap.last_missing_open_time
            )
            for year, month in months:
                proxy = self.archive_client.monthly_klines(
                    symbol=PROXY_SYMBOL,
                    timeframe=timeframe,
                    year=year,
                    month=month,
                )
                archives_read += 1
                synthetic = [
                    _as_synthetic(candle, target_symbol=self.symbol)
                    for candle in proxy
                    if gap.first_missing_open_time <= candle.open_time <= gap.last_missing_open_time
                ]
                stats = self.repository.upsert_candles(synthetic)
                total = total + stats
                self.session.commit()
                LOGGER.info(
                    "continuity_archive_applied symbol=%s timeframe=%s proxy=%s year=%s month=%s "
                    "inserted=%s updated=%s unchanged=%s",
                    self.symbol,
                    timeframe,
                    PROXY_SYMBOL,
                    year,
                    month,
                    stats.inserted,
                    stats.updated,
                    stats.unchanged,
                )

        remaining = self._gaps(timeframe)
        coverage = self.repository.refresh_coverage(
            source=SOURCE,
            symbol=self.symbol,
            timeframe=timeframe,
            gap_count=total_missing_candles(remaining),
            structural_gap_count=total_missing_candles(remaining, kind="structural"),
            unexpected_gap_count=total_missing_candles(remaining, kind="unexpected"),
        )
        self.session.commit()
        return ContinuityResult(
            symbol=self.symbol,
            timeframe=timeframe,
            proxy_symbol=PROXY_SYMBOL,
            archives_read=archives_read,
            inserted=total.inserted,
            updated=total.updated,
            unchanged=total.unchanged,
            synthetic_candle_count=coverage.synthetic_candle_count,
            gap_count=coverage.gap_count,
            structural_gap_count=coverage.structural_gap_count,
            unexpected_gap_count=coverage.unexpected_gap_count,
        )

    def _gaps(self, timeframe: str) -> list[Gap]:
        raw = find_gaps(
            self.repository.open_times(source=SOURCE, symbol=self.symbol, timeframe=timeframe),
            timeframe,
        )
        return classify_gaps(raw, source=SOURCE, symbol=self.symbol)


def _as_synthetic(candle: MarketCandle, *, target_symbol: str) -> MarketCandle:
    return MarketCandle(
        source=SOURCE,
        symbol=target_symbol,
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
        is_closed=True,
        provenance="synthetic_proxy",
        source_symbol=candle.symbol,
        provenance_note=PROVENANCE_NOTE,
    )


def _months_covering(start: datetime, end: datetime) -> list[tuple[int, int]]:
    start_utc = _as_utc(start)
    end_utc = _as_utc(end)
    cursor = datetime(start_utc.year, start_utc.month, 1, tzinfo=UTC)
    result: list[tuple[int, int]] = []
    while cursor <= end_utc:
        result.append((cursor.year, cursor.month))
        if cursor.month == 12:
            cursor = cursor.replace(year=cursor.year + 1, month=1)
        else:
            cursor = cursor.replace(month=cursor.month + 1)
    return result


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
