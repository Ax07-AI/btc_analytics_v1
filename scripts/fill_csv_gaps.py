"""Fill missing candle slots in the CSV market-data exports.

The PostgreSQL market-data layer remains canonical. This utility is only for
repairing the CSV fixtures/exports under ``docs/btc_candles``.

Native gaps are read from BTCUSDC Binance Vision archives. Structural gaps can
be reconstructed from BTCBUSD daily candles; exchange-wide Binance outages use
Coinbase BTC-USD hourly candles. Every reconstruction is ``synthetic_proxy``.
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
import tempfile
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Self

import httpx

BACKEND_ROOT = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.market_data.domain import Gap, MarketCandle
from app.market_data.integrity import classify_gaps, find_gaps
from app.market_data.timeframes import (
    datetime_from_milliseconds,
    milliseconds,
    next_open_time,
    validate_timeframe,
)
from app.market_data.vision import BinanceVisionArchiveClient, BinanceVisionError

DEFAULT_DIRECTORY = Path(__file__).resolve().parents[1] / "docs" / "btc_candles"
DEFAULT_BASE_URL = "https://data.binance.vision"
DEFAULT_SYMBOL = "BTCUSDC"
CSV_PATTERN = "btc_*.csv"

PROVENANCE_COLUMNS = ("provenance", "source_symbol", "provenance_note")
REQUIRED_COLUMNS = {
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
}
BINANCE_PROXY_NOTE = (
    "BTCBUSD used as a BTCUSDC continuity proxy during Binance's USDC/BUSD "
    "1:1 auto-conversion period; price and activity are proxy-market data, "
    "not native BTCUSDC trades"
)
BINANCE_DAILY_AGGREGATION_NOTE = (
    "Aggregated from complete BTCBUSD 1d Binance candles to align the BTCUSDC "
    "calendar; price and activity are proxy-market data, not native BTCUSDC trades"
)
COINBASE_AGGREGATION_NOTE = (
    "Aggregated from Coinbase Exchange BTC-USD 1h candles during a Binance-wide "
    "data outage; price and volume are proxy-market data, not native BTCUSDC trades; "
    "quote volume, trade count, and taker volumes are unavailable from this source"
)


@dataclass(frozen=True, slots=True)
class FillResult:
    path: Path
    timeframe: str
    existing_rows: int
    missing_before: int
    inserted_rows: int
    missing_after: int
    native_rows: int
    synthetic_rows: int


@dataclass(frozen=True, slots=True)
class ExportCandle:
    timeframe: str
    open_time: datetime
    close_time: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    quote_volume: Decimal | None
    trade_count: int | None
    taker_buy_base_volume: Decimal | None
    taker_buy_quote_volume: Decimal | None
    provenance: str
    source_symbol: str
    provenance_note: str


@dataclass(frozen=True, slots=True)
class CoinbaseHourlyCandle:
    open_time: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal


class CoinbaseExchangeClient:
    """Small reader for Coinbase Exchange's public historic BTC-USD candles."""

    def __init__(self, base_url: str = "https://api.exchange.coinbase.com") -> None:
        self._client = httpx.Client(
            base_url=base_url,
            timeout=30.0,
            headers={"User-Agent": "btc-analytics/0.3"},
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def hourly_candles(
        self, *, start: datetime, end: datetime
    ) -> list[CoinbaseHourlyCandle]:
        response = self._client.get(
            "/products/BTC-USD/candles",
            params={
                "start": start.astimezone(UTC).isoformat().replace("+00:00", "Z"),
                "end": end.astimezone(UTC).isoformat().replace("+00:00", "Z"),
                "granularity": "3600",
            },
        )
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, list):
            raise TypeError("Unexpected Coinbase candle response")
        result: list[CoinbaseHourlyCandle] = []
        for row in payload:
            if not isinstance(row, list) or len(row) != 6:
                raise TypeError("Unexpected Coinbase candle row")
            result.append(
                CoinbaseHourlyCandle(
                    open_time=datetime.fromtimestamp(int(row[0]), tz=UTC),
                    low=Decimal(str(row[1])),
                    high=Decimal(str(row[2])),
                    open=Decimal(str(row[3])),
                    close=Decimal(str(row[4])),
                    volume=Decimal(str(row[5])),
                )
            )
        return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fill missing Binance candle slots in docs/btc_candles CSV files"
    )
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--timeframe", help="Only process one timeframe, for example 4h")
    scope.add_argument("--all", action="store_true", help="Process every btc_*.csv file")
    parser.add_argument(
        "--directory",
        type=Path,
        default=DEFAULT_DIRECTORY,
        help=f"CSV directory (default: {DEFAULT_DIRECTORY})",
    )
    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help=f"Binance Vision base URL (default: {DEFAULT_BASE_URL})",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write repaired CSVs; without this flag only a report is produced",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail instead of reporting slots that Binance cannot provide",
    )
    args = parser.parse_args()

    paths = _select_paths(args.directory, timeframe=args.timeframe, all_timeframes=args.all)
    if not paths:
        raise SystemExit(f"No CSV files found in {args.directory}")

    with (
        BinanceVisionArchiveClient(args.base_url, verify_checksum=True) as archive_client,
        CoinbaseExchangeClient() as coinbase_client,
    ):
        for path in paths:
            result = fill_file(
                path,
                archive_client=archive_client,
                coinbase_client=coinbase_client,
                apply=args.apply,
                strict=args.strict,
            )
            print(
                f"{result.path}: timeframe={result.timeframe} "
                f"rows={result.existing_rows} missing_before={result.missing_before} "
                f"inserted={result.inserted_rows} missing_after={result.missing_after} "
                f"native={result.native_rows} synthetic={result.synthetic_rows}"
            )


def fill_file(
    path: Path,
    *,
    archive_client: BinanceVisionArchiveClient,
    coinbase_client: CoinbaseExchangeClient | None = None,
    apply: bool = False,
    strict: bool = False,
) -> FillResult:
    """Inspect and optionally fill one CSV file.

    A second run writes no additional rows for slots already recovered.
    Existing rows are not changed except for provenance columns, which receive
    native defaults when the export predates provenance support.
    """

    rows, fieldnames = _read_rows(path)
    timeframe = _single_timeframe(rows, path)
    validate_timeframe(timeframe)
    existing_times = [datetime_from_milliseconds(int(row["open_time"])) for row in rows]
    _validate_order_and_uniqueness(existing_times, path)

    gaps = classify_gaps(
        find_gaps(existing_times, timeframe),
        source="binance_spot",
        symbol=DEFAULT_SYMBOL,
    )
    missing_slots = {
        slot
        for gap in gaps
        for slot in _slots(gap.first_missing_open_time, gap.last_missing_open_time, timeframe)
    }
    missing_before = len(missing_slots)
    fetched = _fetch_direct_gap_candles(
        gaps,
        timeframe=timeframe,
        archive_client=archive_client,
        expected_slots=missing_slots,
    )
    fetched_slots = {candle.open_time for candle in fetched}
    unresolved = sorted(missing_slots - fetched_slots)
    reconstructed = _reconstruct_gap_candles(
        gaps,
        timeframe=timeframe,
        archive_client=archive_client,
        coinbase_client=coinbase_client,
        expected_slots=set(unresolved),
    )
    fetched.extend(reconstructed)
    fetched_slots = {candle.open_time for candle in fetched}
    unresolved = sorted(missing_slots - fetched_slots)
    if unresolved and strict:
        preview = ", ".join(value.isoformat() for value in unresolved[:5])
        raise RuntimeError(
            f"{path}: Binance archives did not provide {len(unresolved)} expected "
            f"candle(s), first slots: {preview}"
        )

    output_rows = rows + [_csv_row(candle, template=rows[0]) for candle in fetched]
    output_rows.sort(key=lambda row: int(row["open_time"]))
    output_fieldnames = _with_provenance_columns(fieldnames)
    for row in output_rows:
        _set_default_provenance(row)

    if apply and (fetched or not set(PROVENANCE_COLUMNS).issubset(fieldnames)):
        _atomic_write(path, output_fieldnames, output_rows)

    return FillResult(
        path=path,
        timeframe=timeframe,
        existing_rows=len(rows),
        missing_before=missing_before,
        inserted_rows=len(fetched),
        missing_after=len(unresolved),
        native_rows=sum(1 for row in output_rows if row["provenance"] == "native"),
        synthetic_rows=sum(
            1 for row in output_rows if row["provenance"] == "synthetic_proxy"
        ),
    )


def _select_paths(directory: Path, *, timeframe: str | None, all_timeframes: bool) -> list[Path]:
    paths = sorted(directory.glob(CSV_PATTERN))
    if timeframe is not None:
        validate_timeframe(timeframe)
        expected = directory / f"btc_{timeframe}.csv"
        if not expected.is_file():
            raise SystemExit(f"CSV file not found for timeframe {timeframe}: {expected}")
        return [expected]
    if not all_timeframes and len(paths) > 1:
        raise SystemExit("Choose --timeframe or --all when more than one CSV file exists")
    return paths


def _read_rows(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = list(reader.fieldnames or [])
        missing_columns = REQUIRED_COLUMNS - set(fieldnames)
        if missing_columns:
            names = ", ".join(sorted(missing_columns))
            raise ValueError(f"{path}: missing required CSV columns: {names}")
        rows = list(reader)
    if not rows:
        raise ValueError(f"{path}: CSV has no candle rows")
    return rows, fieldnames


def _single_timeframe(rows: list[dict[str, str]], path: Path) -> str:
    timeframes = {row["timeframe"] for row in rows}
    if len(timeframes) != 1:
        raise ValueError(f"{path}: expected exactly one timeframe, got {sorted(timeframes)}")
    return next(iter(timeframes))


def _validate_order_and_uniqueness(times: list[datetime], path: Path) -> None:
    if times != sorted(times):
        raise ValueError(f"{path}: open_time rows are not sorted ascending")
    if len(times) != len(set(times)):
        raise ValueError(f"{path}: duplicate open_time values found")


def _fetch_direct_gap_candles(
    gaps: Iterable[Gap],
    *,
    timeframe: str,
    archive_client: BinanceVisionArchiveClient,
    expected_slots: set[datetime],
) -> list[ExportCandle]:
    cache: dict[tuple[str, int, int], list[MarketCandle]] = {}
    result: dict[datetime, ExportCandle] = {}
    for gap in gaps:
        source_symbol = "BTCBUSD" if gap.kind == "structural" else DEFAULT_SYMBOL
        for year, month in _months_covering(gap.first_missing_open_time, gap.last_missing_open_time):
            key = (source_symbol, year, month)
            if key not in cache:
                try:
                    cache[key] = archive_client.monthly_klines(
                        symbol=source_symbol,
                        timeframe=timeframe,
                        year=year,
                        month=month,
                    )
                except BinanceVisionError as exc:
                    if "archive not found" not in str(exc):
                        raise
                    cache[key] = []
            for candle in cache[key]:
                if (
                    gap.first_missing_open_time <= candle.open_time <= gap.last_missing_open_time
                    and candle.open_time in expected_slots
                ):
                    result[candle.open_time] = _from_binance_candle(
                        candle,
                        provenance="synthetic_proxy" if gap.kind == "structural" else "native",
                        source_symbol="BTCBUSD" if gap.kind == "structural" else DEFAULT_SYMBOL,
                        provenance_note=BINANCE_PROXY_NOTE if gap.kind == "structural" else "",
                    )
    return [result[key] for key in sorted(result)]


def _reconstruct_gap_candles(
    gaps: Iterable[Gap],
    *,
    timeframe: str,
    archive_client: BinanceVisionArchiveClient,
    coinbase_client: CoinbaseExchangeClient | None,
    expected_slots: set[datetime],
) -> list[ExportCandle]:
    result: dict[datetime, ExportCandle] = {}
    daily_cache: dict[tuple[int, int], list[MarketCandle]] = {}
    for gap in gaps:
        gap_slots = set(
            _slots(gap.first_missing_open_time, gap.last_missing_open_time, timeframe)
        ) & expected_slots
        if not gap_slots:
            continue
        if gap.kind == "structural" and timeframe in {"3d", "1w"}:
            for open_time in sorted(gap_slots):
                candle = _aggregate_binance_daily_proxy(
                    open_time=open_time,
                    timeframe=timeframe,
                    archive_client=archive_client,
                    daily_cache=daily_cache,
                )
                if candle is not None:
                    result[open_time] = candle
        elif gap.kind == "unexpected" and timeframe == "4h" and coinbase_client is not None:
            for open_time in sorted(gap_slots):
                candle = _aggregate_coinbase_hourly_proxy(
                    open_time=open_time,
                    coinbase_client=coinbase_client,
                )
                if candle is not None:
                    result[open_time] = candle
    return [result[key] for key in sorted(result)]


def _aggregate_binance_daily_proxy(
    *,
    open_time: datetime,
    timeframe: str,
    archive_client: BinanceVisionArchiveClient,
    daily_cache: dict[tuple[int, int], list[MarketCandle]],
) -> ExportCandle | None:
    end = next_open_time(open_time, timeframe)
    expected_daily_slots = list(_slots_until(open_time, end, "1d"))
    rows_by_time: dict[datetime, MarketCandle] = {}
    for year, month in _months_covering(open_time, end):
        key = (year, month)
        if key not in daily_cache:
            try:
                daily_cache[key] = archive_client.monthly_klines(
                    symbol="BTCBUSD", timeframe="1d", year=year, month=month
                )
            except BinanceVisionError as exc:
                if "archive not found" not in str(exc):
                    raise
                return None
        rows = daily_cache[key]
        rows_by_time.update({row.open_time: row for row in rows})
    daily_rows = [rows_by_time.get(slot) for slot in expected_daily_slots]
    if any(row is None for row in daily_rows):
        return None
    return _aggregate_binance_rows(
        [row for row in daily_rows if row is not None],
        timeframe=timeframe,
        open_time=open_time,
        source_symbol="BTCBUSD",
        provenance_note=BINANCE_DAILY_AGGREGATION_NOTE,
    )


def _aggregate_coinbase_hourly_proxy(
    *,
    open_time: datetime,
    coinbase_client: CoinbaseExchangeClient,
) -> ExportCandle | None:
    end = next_open_time(open_time, "4h")
    expected_hourly_slots = list(_slots_until(open_time, end, "1h"))
    rows_by_time = {
        row.open_time: row
        for row in coinbase_client.hourly_candles(start=open_time, end=end)
    }
    hourly_rows = [rows_by_time.get(slot) for slot in expected_hourly_slots]
    if any(row is None for row in hourly_rows):
        return None
    rows = [row for row in hourly_rows if row is not None]
    return ExportCandle(
        timeframe="4h",
        open_time=open_time,
        close_time=end - timedelta(milliseconds=1),
        open=rows[0].open,
        high=max(row.high for row in rows),
        low=min(row.low for row in rows),
        close=rows[-1].close,
        volume=sum((row.volume for row in rows), Decimal()),
        quote_volume=None,
        trade_count=None,
        taker_buy_base_volume=None,
        taker_buy_quote_volume=None,
        provenance="synthetic_proxy",
        source_symbol="BTC-USD",
        provenance_note=COINBASE_AGGREGATION_NOTE,
    )


def _aggregate_binance_rows(
    rows: list[MarketCandle],
    *,
    timeframe: str,
    open_time: datetime,
    source_symbol: str,
    provenance_note: str,
) -> ExportCandle:
    return ExportCandle(
        timeframe=timeframe,
        open_time=open_time,
        close_time=rows[-1].close_time,
        open=rows[0].open,
        high=max(row.high for row in rows),
        low=min(row.low for row in rows),
        close=rows[-1].close,
        volume=sum((row.volume for row in rows), Decimal()),
        quote_volume=sum((row.quote_volume for row in rows), Decimal()),
        trade_count=sum(row.trade_count for row in rows),
        taker_buy_base_volume=sum((row.taker_buy_base_volume for row in rows), Decimal()),
        taker_buy_quote_volume=sum((row.taker_buy_quote_volume for row in rows), Decimal()),
        provenance="synthetic_proxy",
        source_symbol=source_symbol,
        provenance_note=provenance_note,
    )


def _from_binance_candle(
    candle: MarketCandle,
    *,
    provenance: str,
    source_symbol: str,
    provenance_note: str,
) -> ExportCandle:
    return ExportCandle(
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
        provenance=provenance,
        source_symbol=source_symbol,
        provenance_note=provenance_note,
    )


def _csv_row(candle: ExportCandle, *, template: dict[str, str]) -> dict[str, str]:
    row = {key: "" for key in template}
    row.update(
        {
            "exchange_id": template.get("exchange_id", "binance"),
            "market_type": template.get("market_type", "spot"),
            "symbol": template.get("symbol", "BTC/USDC"),
            "timeframe": candle.timeframe,
            "open_time": str(milliseconds(candle.open_time)),
            "open": str(candle.open),
            "high": str(candle.high),
            "low": str(candle.low),
            "close": str(candle.close),
            "volume": str(candle.volume),
            "close_time": str(milliseconds(candle.close_time)),
            "is_closed": "1",
            "quote_volume": _decimal_text(candle.quote_volume),
            "trade_count": "" if candle.trade_count is None else str(candle.trade_count),
            "taker_buy_base_volume": _decimal_text(candle.taker_buy_base_volume),
            "taker_buy_quote_volume": _decimal_text(candle.taker_buy_quote_volume),
            "provenance": candle.provenance,
            "source_symbol": candle.source_symbol or DEFAULT_SYMBOL,
            "provenance_note": candle.provenance_note or "",
        }
    )
    return row


def _with_provenance_columns(fieldnames: list[str]) -> list[str]:
    return fieldnames + [column for column in PROVENANCE_COLUMNS if column not in fieldnames]


def _set_default_provenance(row: dict[str, str]) -> None:
    row.setdefault("provenance", "native")
    if not row["provenance"]:
        row["provenance"] = "native"
    row.setdefault("source_symbol", DEFAULT_SYMBOL)
    if not row["source_symbol"]:
        row["source_symbol"] = DEFAULT_SYMBOL
    row.setdefault("provenance_note", "")


def _decimal_text(value: Decimal | None) -> str:
    return "" if value is None else str(value)


def _slots(start: datetime, end: datetime, timeframe: str) -> Iterable[datetime]:
    current = start
    while current <= end:
        yield current
        current = next_open_time(current, timeframe)


def _slots_until(start: datetime, end: datetime, timeframe: str) -> Iterable[datetime]:
    current = start
    while current < end:
        yield current
        current = next_open_time(current, timeframe)


def _months_covering(start: datetime, end: datetime) -> list[tuple[int, int]]:
    current = start.astimezone(UTC).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    end_utc = end.astimezone(UTC)
    result: list[tuple[int, int]] = []
    while current <= end_utc:
        result.append((current.year, current.month))
        if current.month == 12:
            current = current.replace(year=current.year + 1, month=1)
        else:
            current = current.replace(month=current.month + 1)
    return result


def _atomic_write(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temporary_name, path)
    except Exception:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise


if __name__ == "__main__":
    main()
