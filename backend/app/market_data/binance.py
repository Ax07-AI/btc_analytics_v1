import logging
import time
from collections.abc import Callable
from decimal import Decimal
from typing import Any, cast

import httpx

from app.market_data.domain import MarketCandle
from app.market_data.timeframes import datetime_from_milliseconds, validate_timeframe

LOGGER = logging.getLogger(__name__)
SOURCE = "binance_spot"


class BinanceMarketDataError(RuntimeError):
    pass


class BinanceMarketDataClient:
    """Small public-market-data client. No API key is required for these endpoints."""

    def __init__(
        self,
        base_url: str,
        *,
        timeout_seconds: float = 20.0,
        max_retries: int = 5,
        client: httpx.Client | None = None,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        self._max_retries = max_retries
        self._sleeper = sleeper
        self._owns_client = client is None
        self._client = client or httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=timeout_seconds,
            headers={"User-Agent": "btc-analytics/0.2"},
        )

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "BinanceMarketDataClient":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def server_time_ms(self) -> int:
        payload = self._get_json("/api/v3/time")
        if not isinstance(payload, dict) or not isinstance(payload.get("serverTime"), int):
            raise BinanceMarketDataError("Unexpected Binance server time payload")
        return cast(int, payload["serverTime"])

    def validate_symbol(self, symbol: str) -> None:
        payload = self._get_json("/api/v3/exchangeInfo", params={"symbol": symbol})
        if not isinstance(payload, dict):
            raise BinanceMarketDataError("Unexpected Binance exchangeInfo payload")
        symbols = payload.get("symbols")
        if not isinstance(symbols, list) or not symbols:
            raise BinanceMarketDataError(f"Binance symbol {symbol} was not found")
        item = symbols[0]
        if not isinstance(item, dict) or item.get("symbol") != symbol:
            raise BinanceMarketDataError(
                f"Binance returned unexpected symbol metadata for {symbol}"
            )

    def klines(
        self,
        *,
        symbol: str,
        timeframe: str,
        server_time_ms: int,
        start_time_ms: int | None = None,
        end_time_ms: int | None = None,
        limit: int = 1000,
    ) -> list[MarketCandle]:
        validate_timeframe(timeframe)
        if not 1 <= limit <= 1000:
            raise ValueError("Binance kline limit must be between 1 and 1000")

        params: dict[str, str | int] = {
            "symbol": symbol,
            "interval": timeframe,
            "timeZone": "0",
            "limit": limit,
        }
        if start_time_ms is not None:
            params["startTime"] = start_time_ms
        if end_time_ms is not None:
            params["endTime"] = end_time_ms

        payload = self._get_json("/api/v3/klines", params=params)
        if not isinstance(payload, list):
            raise BinanceMarketDataError("Unexpected Binance klines payload")

        candles: list[MarketCandle] = []
        previous_open_time_ms: int | None = None
        for raw in payload:
            if not isinstance(raw, list) or len(raw) < 11:
                raise BinanceMarketDataError("Unexpected Binance kline row")
            open_time_ms = _as_int(raw[0])
            close_time_ms = _as_int(raw[6])
            if previous_open_time_ms is not None and open_time_ms <= previous_open_time_ms:
                raise BinanceMarketDataError("Binance klines are not strictly ordered by open time")
            previous_open_time_ms = open_time_ms

            candle = MarketCandle(
                source=SOURCE,
                symbol=symbol,
                timeframe=timeframe,
                open_time=datetime_from_milliseconds(open_time_ms),
                close_time=datetime_from_milliseconds(close_time_ms),
                open=Decimal(str(raw[1])),
                high=Decimal(str(raw[2])),
                low=Decimal(str(raw[3])),
                close=Decimal(str(raw[4])),
                volume=Decimal(str(raw[5])),
                quote_volume=Decimal(str(raw[7])),
                trade_count=_as_int(raw[8]),
                taker_buy_base_volume=Decimal(str(raw[9])),
                taker_buy_quote_volume=Decimal(str(raw[10])),
                is_closed=close_time_ms < server_time_ms,
            )
            _validate_candle(candle)
            candles.append(candle)
        return candles

    def _get_json(
        self,
        path: str,
        *,
        params: dict[str, str | int] | None = None,
    ) -> Any:
        last_error: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(path, params=params)
                if response.status_code in {418, 429}:
                    delay = _retry_after(response, attempt)
                    LOGGER.warning(
                        "binance_rate_limited status=%s retry_in=%s attempt=%s",
                        response.status_code,
                        delay,
                        attempt + 1,
                    )
                    if attempt >= self._max_retries:
                        response.raise_for_status()
                    self._sleeper(delay)
                    continue
                if 500 <= response.status_code < 600:
                    delay = min(2**attempt, 30)
                    LOGGER.warning(
                        "binance_server_error status=%s retry_in=%s attempt=%s",
                        response.status_code,
                        delay,
                        attempt + 1,
                    )
                    if attempt >= self._max_retries:
                        response.raise_for_status()
                    self._sleeper(float(delay))
                    continue
                response.raise_for_status()
                return response.json()
            except (httpx.HTTPError, ValueError) as exc:
                last_error = exc
                if attempt >= self._max_retries:
                    break
                delay = min(2**attempt, 30)
                self._sleeper(float(delay))

        raise BinanceMarketDataError(
            f"Binance request failed for {path}: {last_error}"
        ) from last_error


def _retry_after(response: httpx.Response, attempt: int) -> float:
    header = response.headers.get("Retry-After")
    if header is not None:
        try:
            return max(float(header), 0.0)
        except ValueError:
            pass
    return float(min(2**attempt, 60))


def _as_int(value: object) -> int:
    if isinstance(value, bool):
        raise BinanceMarketDataError("Unexpected boolean where integer was expected")
    if isinstance(value, int):
        return value
    try:
        return int(str(value))
    except ValueError as exc:
        raise BinanceMarketDataError(f"Could not parse integer value {value!r}") from exc


def _validate_candle(candle: MarketCandle) -> None:
    if candle.close_time < candle.open_time:
        raise BinanceMarketDataError("Kline close_time precedes open_time")
    if candle.low > min(candle.open, candle.close) or candle.high < max(
        candle.open, candle.close
    ):
        raise BinanceMarketDataError("Kline OHLC values are inconsistent")
    if candle.low > candle.high:
        raise BinanceMarketDataError("Kline low is above high")
    if (
        candle.volume < 0
        or candle.quote_volume < 0
        or candle.taker_buy_base_volume < 0
        or candle.taker_buy_quote_volume < 0
        or candle.trade_count < 0
    ):
        raise BinanceMarketDataError("Kline volume/trade fields must be non-negative")
