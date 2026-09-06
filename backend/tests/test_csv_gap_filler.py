import csv
import sys
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from app.market_data.domain import MarketCandle
from app.market_data.timeframes import milliseconds

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from fill_csv_gaps import CoinbaseHourlyCandle, fill_file  # noqa: E402


class FakeArchiveClient:
    def __init__(self, rows: list[MarketCandle]) -> None:
        self.rows = rows

    def monthly_klines(
        self, *, symbol: str, timeframe: str, year: int, month: int
    ) -> list[MarketCandle]:
        return [
            row
            for row in self.rows
            if row.symbol == symbol
            and row.timeframe == timeframe
            and row.open_time.year == year
            and row.open_time.month == month
        ]


class FakeCoinbaseClient:
    def __init__(self, rows: list[CoinbaseHourlyCandle]) -> None:
        self.rows = rows

    def hourly_candles(
        self, *, start: datetime, end: datetime
    ) -> list[CoinbaseHourlyCandle]:
        return [row for row in self.rows if start <= row.open_time < end]


def _candle(
    symbol: str,
    open_time: datetime,
    close: str,
    *,
    timeframe: str = "1d",
) -> MarketCandle:
    duration = {
        "1d": timedelta(days=1),
        "3d": timedelta(days=3),
        "4h": timedelta(hours=4),
    }[timeframe]
    return MarketCandle(
        source="binance_spot",
        symbol=symbol,
        timeframe=timeframe,
        open_time=open_time,
        close_time=open_time + duration - timedelta(milliseconds=1),
        open=Decimal(close),
        high=Decimal(close) + 1,
        low=Decimal(close) - 1,
        close=Decimal(close),
        volume=Decimal("10"),
        quote_volume=Decimal("1000"),
        trade_count=10,
        taker_buy_base_volume=Decimal("5"),
        taker_buy_quote_volume=Decimal("500"),
        is_closed=True,
    )


def _write_csv(path: Path, rows: list[MarketCandle]) -> None:
    fields = [
        "exchange_id",
        "market_type",
        "symbol",
        "timeframe",
        "open_time",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "close_time",
        "is_closed",
        "quote_volume",
        "trade_count",
        "taker_buy_base_volume",
        "taker_buy_quote_volume",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for candle in rows:
            writer.writerow(
                {
                    "exchange_id": "binance",
                    "market_type": "spot",
                    "symbol": "BTC/USDC",
                    "timeframe": rows[0].timeframe,
                    "open_time": str(milliseconds(candle.open_time)),
                    "open": str(candle.open),
                    "high": str(candle.high),
                    "low": str(candle.low),
                    "close": str(candle.close),
                    "volume": str(candle.volume),
                    "close_time": str(milliseconds(candle.close_time)),
                    "is_closed": "1",
                }
            )


def test_fill_file_uses_proxy_only_for_structural_gap_and_is_idempotent(tmp_path: Path) -> None:
    path = tmp_path / "btc_1d.csv"
    first = _candle("BTCUSDC", datetime(2022, 9, 29, tzinfo=UTC), "100")
    last = _candle("BTCUSDC", datetime(2022, 10, 2, tzinfo=UTC), "103")
    proxy = _candle("BTCBUSD", datetime(2022, 9, 30, tzinfo=UTC), "101")
    proxy2 = _candle("BTCBUSD", datetime(2022, 10, 1, tzinfo=UTC), "102")
    _write_csv(path, [first, last])

    result = fill_file(
        path,
        archive_client=FakeArchiveClient([proxy, proxy2]),  # type: ignore[arg-type]
        apply=True,
    )

    assert result.inserted_rows == 2
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert [row["provenance"] for row in rows] == [
        "native",
        "synthetic_proxy",
        "synthetic_proxy",
        "native",
    ]
    assert rows[1]["source_symbol"] == "BTCBUSD"

    second = fill_file(
        path,
        archive_client=FakeArchiveClient([proxy, proxy2]),  # type: ignore[arg-type]
        apply=True,
    )
    assert second.missing_before == 0
    assert second.inserted_rows == 0


def test_fill_file_rejects_proxy_candles_on_a_different_calendar(
    tmp_path: Path,
) -> None:
    path = tmp_path / "btc_3d.csv"
    first = _candle("BTCUSDC", datetime(2022, 9, 28, tzinfo=UTC), "100", timeframe="3d")
    last = _candle("BTCUSDC", datetime(2022, 10, 4, tzinfo=UTC), "104", timeframe="3d")
    offset_proxy = _candle(
        "BTCBUSD", datetime(2022, 10, 3, tzinfo=UTC), "103", timeframe="3d"
    )
    _write_csv(path, [first, last])

    result = fill_file(
        path,
        archive_client=FakeArchiveClient([offset_proxy]),  # type: ignore[arg-type]
        apply=False,
    )

    assert result.inserted_rows == 0
    assert result.missing_before == 1
    assert result.missing_after == 1


def test_fill_file_aggregates_btcbusd_daily_candles_for_a_structural_3d_gap(
    tmp_path: Path,
) -> None:
    path = tmp_path / "btc_3d.csv"
    first = _candle("BTCUSDC", datetime(2022, 9, 28, tzinfo=UTC), "100", timeframe="3d")
    last = _candle("BTCUSDC", datetime(2022, 10, 4, tzinfo=UTC), "104", timeframe="3d")
    proxy_daily = [
        _candle("BTCBUSD", datetime(2022, 10, day, tzinfo=UTC), str(100 + day))
        for day in (1, 2, 3)
    ]
    _write_csv(path, [first, last])

    result = fill_file(
        path,
        archive_client=FakeArchiveClient(proxy_daily),  # type: ignore[arg-type]
        apply=True,
    )

    assert result.inserted_rows == 1
    assert result.missing_after == 0
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert rows[1]["source_symbol"] == "BTCBUSD"
    assert "Aggregated from complete BTCBUSD 1d" in rows[1]["provenance_note"]


def test_fill_file_aggregates_coinbase_hourly_candles_for_an_unexpected_4h_gap(
    tmp_path: Path,
) -> None:
    path = tmp_path / "btc_4h.csv"
    start = datetime(2026, 1, 1, tzinfo=UTC)
    first = _candle("BTCUSDC", start, "100", timeframe="4h")
    last = _candle("BTCUSDC", start + timedelta(hours=8), "108", timeframe="4h")
    coinbase_rows = [
        CoinbaseHourlyCandle(
            open_time=start + timedelta(hours=4 + offset),
            open=Decimal(str(104 + offset)),
            high=Decimal(str(105 + offset)),
            low=Decimal(str(103 + offset)),
            close=Decimal(str(104.5 + offset)),
            volume=Decimal("10"),
        )
        for offset in range(4)
    ]
    _write_csv(path, [first, last])

    result = fill_file(
        path,
        archive_client=FakeArchiveClient([]),  # type: ignore[arg-type]
        coinbase_client=FakeCoinbaseClient(coinbase_rows),  # type: ignore[arg-type]
        apply=True,
    )

    assert result.inserted_rows == 1
    assert result.missing_after == 0
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert rows[1]["source_symbol"] == "BTC-USD"
    assert rows[1]["quote_volume"] == ""
    assert rows[1]["trade_count"] == ""
