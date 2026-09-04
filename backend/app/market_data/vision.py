import csv
import hashlib
import io
import logging
import time
import zipfile
from collections.abc import Callable
from decimal import Decimal

import httpx

from app.market_data.domain import MarketCandle
from app.market_data.timeframes import datetime_from_milliseconds, validate_timeframe

LOGGER = logging.getLogger(__name__)
ARCHIVE_SOURCE = "binance_spot"


class BinanceVisionError(RuntimeError):
    pass


class BinanceVisionArchiveClient:
    """Read official Binance public kline archives from data.binance.vision."""

    def __init__(
        self,
        base_url: str = "https://data.binance.vision",
        *,
        timeout_seconds: float = 60.0,
        max_retries: int = 5,
        verify_checksum: bool = True,
        client: httpx.Client | None = None,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._max_retries = max_retries
        self._verify_checksum = verify_checksum
        self._sleeper = sleeper
        self._owns_client = client is None
        self._client = client or httpx.Client(
            timeout=timeout_seconds,
            headers={"User-Agent": "btc-analytics/0.3"},
            follow_redirects=True,
        )

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "BinanceVisionArchiveClient":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def monthly_klines(
        self,
        *,
        symbol: str,
        timeframe: str,
        year: int,
        month: int,
    ) -> list[MarketCandle]:
        validate_timeframe(timeframe)
        archive_interval = "1mo" if timeframe == "1M" else timeframe
        filename = f"{symbol}-{archive_interval}-{year:04d}-{month:02d}.zip"
        path = f"/data/spot/monthly/klines/{symbol}/{archive_interval}/{filename}"
        payload = self._get_bytes(path)
        if self._verify_checksum:
            expected = self._checksum(path)
            actual = hashlib.sha256(payload).hexdigest()
            if expected.lower() != actual.lower():
                raise BinanceVisionError(
                    f"Checksum mismatch for {filename}: expected {expected}, got {actual}"
                )
        return _parse_kline_zip(payload, symbol=symbol, timeframe=timeframe)

    def _checksum(self, path: str) -> str:
        payload = self._get_bytes(f"{path}.CHECKSUM")
        text = payload.decode("utf-8").strip()
        token = text.split()[0] if text else ""
        if len(token) != 64:
            raise BinanceVisionError(f"Unexpected checksum payload for {path}")
        return token

    def _get_bytes(self, path: str) -> bytes:
        url = f"{self._base_url}{path}"
        last_error: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(url)
                if response.status_code == 404:
                    raise BinanceVisionError(f"Binance archive not found: {url}")
                if response.status_code in {418, 429} or 500 <= response.status_code < 600:
                    if attempt >= self._max_retries:
                        response.raise_for_status()
                    delay = _retry_after(response, attempt)
                    LOGGER.warning(
                        "binance_vision_retry status=%s retry_in=%s attempt=%s url=%s",
                        response.status_code,
                        delay,
                        attempt + 1,
                        url,
                    )
                    self._sleeper(delay)
                    continue
                response.raise_for_status()
                return response.content
            except BinanceVisionError:
                raise
            except httpx.HTTPError as exc:
                last_error = exc
                if attempt >= self._max_retries:
                    break
                self._sleeper(float(min(2**attempt, 30)))
        raise BinanceVisionError(
            f"Binance archive request failed for {url}: {last_error}"
        ) from last_error


def _parse_kline_zip(payload: bytes, *, symbol: str, timeframe: str) -> list[MarketCandle]:
    try:
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            names = [name for name in archive.namelist() if not name.endswith("/")]
            if len(names) != 1:
                raise BinanceVisionError("Expected exactly one CSV file in Binance kline archive")
            with archive.open(names[0]) as raw_file:
                text = io.TextIOWrapper(raw_file, encoding="utf-8", newline="")
                reader = csv.reader(text)
                rows = list(reader)
    except (zipfile.BadZipFile, UnicodeDecodeError) as exc:
        raise BinanceVisionError("Invalid Binance kline ZIP archive") from exc

    candles: list[MarketCandle] = []
    previous_open_ms: int | None = None
    for row in rows:
        if len(row) < 11:
            raise BinanceVisionError("Unexpected Binance archive kline row")
        open_ms = _timestamp_to_ms(row[0])
        close_ms = _timestamp_to_ms(row[6])
        if previous_open_ms is not None and open_ms <= previous_open_ms:
            raise BinanceVisionError("Archive klines are not strictly ordered by open time")
        previous_open_ms = open_ms
        candle = MarketCandle(
            source=ARCHIVE_SOURCE,
            symbol=symbol,
            timeframe=timeframe,
            open_time=datetime_from_milliseconds(open_ms),
            close_time=datetime_from_milliseconds(close_ms),
            open=Decimal(row[1]),
            high=Decimal(row[2]),
            low=Decimal(row[3]),
            close=Decimal(row[4]),
            volume=Decimal(row[5]),
            quote_volume=Decimal(row[7]),
            trade_count=int(row[8]),
            taker_buy_base_volume=Decimal(row[9]),
            taker_buy_quote_volume=Decimal(row[10]),
            is_closed=True,
        )
        _validate_archive_candle(candle)
        candles.append(candle)
    return candles


def _timestamp_to_ms(value: str) -> int:
    parsed = int(value)
    # Binance Spot archives use microseconds from 2025 onward. Historical P2.2
    # reconstruction is earlier, but keeping the parser future-proof costs nothing.
    return parsed // 1000 if parsed >= 100_000_000_000_000 else parsed


def _validate_archive_candle(candle: MarketCandle) -> None:
    if candle.close_time < candle.open_time:
        raise BinanceVisionError("Archive kline close_time precedes open_time")
    if candle.low > min(candle.open, candle.close):
        raise BinanceVisionError("Archive kline low is inconsistent with open/close")
    if candle.high < max(candle.open, candle.close):
        raise BinanceVisionError("Archive kline high is inconsistent with open/close")
    if candle.low > candle.high:
        raise BinanceVisionError("Archive kline low is above high")


def _retry_after(response: httpx.Response, attempt: int) -> float:
    header = response.headers.get("Retry-After")
    if header is not None:
        try:
            return max(float(header), 0.0)
        except ValueError:
            pass
    return float(min(2**attempt, 60))
