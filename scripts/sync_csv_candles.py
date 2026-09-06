"""Synchronize the CSV candle exports with the latest Binance candles.

This updates the CSV hand-off directly. PostgreSQL remains the canonical store;
the Make target can update both stores in sequence.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import get_settings
from app.market_data.binance import BinanceMarketDataClient
from app.market_data.timeframes import milliseconds, validate_timeframe
from fill_csv_gaps import (
    DEFAULT_DIRECTORY,
    DEFAULT_SYMBOL,
    _atomic_write,
    _csv_row,
    _from_binance_candle,
    _read_rows,
    _set_default_provenance,
    _single_timeframe,
    _with_provenance_columns,
)


@dataclass(frozen=True, slots=True)
class SyncResult:
    path: Path
    timeframe: str
    rows_before: int
    fetched_rows: int
    rows_after: int


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Synchronize the latest Binance candles into CSV exports"
    )
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--timeframe")
    scope.add_argument("--all", action="store_true", dest="all_timeframes")
    parser.add_argument("--directory", type=Path, default=DEFAULT_DIRECTORY)
    parser.add_argument("--apply", action="store_true", help="Write the CSV files")
    args = parser.parse_args()

    paths = _select_paths(args.directory, args.timeframe, args.all_timeframes)
    settings = get_settings()
    with BinanceMarketDataClient(
        settings.binance_base_url,
        timeout_seconds=settings.binance_timeout_seconds,
        max_retries=settings.binance_max_retries,
    ) as client:
        for path in paths:
            result = sync_file(path, client=client, apply=args.apply)
            print(
                f"{result.path}: timeframe={result.timeframe} rows_before={result.rows_before} "
                f"fetched={result.fetched_rows} rows_after={result.rows_after}"
            )


def sync_file(
    path: Path,
    *,
    client: BinanceMarketDataClient,
    apply: bool = False,
) -> SyncResult:
    rows, fieldnames = _read_rows(path)
    timeframe = _single_timeframe(rows, path)
    validate_timeframe(timeframe)
    latest_open_ms = max(int(row["open_time"]) for row in rows)
    server_time_ms = client.server_time_ms()
    candles = client.klines(
        symbol=DEFAULT_SYMBOL,
        timeframe=timeframe,
        server_time_ms=server_time_ms,
        start_time_ms=latest_open_ms,
        limit=1000,
    )

    by_open_time = {int(row["open_time"]): row for row in rows}
    for candle in candles:
        export_candle = _from_binance_candle(
            candle,
            provenance="native",
            source_symbol=DEFAULT_SYMBOL,
            provenance_note="",
        )
        row = _csv_row(export_candle, template=rows[0])
        by_open_time[milliseconds(export_candle.open_time)] = row

    output_rows = list(by_open_time.values())
    output_rows.sort(key=lambda row: int(row["open_time"]))
    output_fieldnames = _with_provenance_columns(fieldnames)
    for row in output_rows:
        _set_default_provenance(row)
    if apply and (candles or not set(output_fieldnames).issubset(fieldnames)):
        _atomic_write(path, output_fieldnames, output_rows)

    return SyncResult(
        path=path,
        timeframe=timeframe,
        rows_before=len(rows),
        fetched_rows=len(candles),
        rows_after=len(output_rows),
    )


def _select_paths(directory: Path, timeframe: str | None, all_timeframes: bool) -> list[Path]:
    if timeframe is not None:
        validate_timeframe(timeframe)
        path = directory / f"btc_{timeframe}.csv"
        if not path.is_file():
            raise SystemExit(f"CSV file not found for timeframe {timeframe}: {path}")
        return [path]
    if not all_timeframes:
        raise SystemExit("Choose --timeframe or --all")
    return sorted(directory.glob("btc_*.csv"))


if __name__ == "__main__":
    main()
