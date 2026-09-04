from decimal import Decimal

import httpx

from app.market_data.binance import BinanceMarketDataClient


def test_binance_client_parses_kline_without_float_rounding() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["timeZone"] == "0"
        return httpx.Response(
            200,
            json=[
                [
                    1_757_001_600_000,
                    "110000.12345678",
                    "111000.12345678",
                    "109000.12345678",
                    "110500.12345678",
                    "12.34567890",
                    1_757_005_199_999,
                    "1364197.53086410",
                    1234,
                    "6.12345678",
                    "676543.21098765",
                    "0",
                ]
            ],
        )

    http_client = httpx.Client(
        base_url="https://example.test", transport=httpx.MockTransport(handler)
    )
    client = BinanceMarketDataClient("https://example.test", client=http_client)

    candles = client.klines(
        symbol="BTCUSDC",
        timeframe="1h",
        server_time_ms=1_757_005_200_000,
    )

    assert len(candles) == 1
    assert candles[0].open == Decimal("110000.12345678")
    assert candles[0].quote_volume == Decimal("1364197.53086410")
    assert candles[0].is_closed is True


def test_binance_client_retries_rate_limit() -> None:
    attempts = 0
    sleeps: list[float] = []

    def handler(_: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(429, headers={"Retry-After": "0"}, json={"code": -1003})
        return httpx.Response(200, json={"serverTime": 1_757_005_200_000})

    http_client = httpx.Client(
        base_url="https://example.test", transport=httpx.MockTransport(handler)
    )
    client = BinanceMarketDataClient(
        "https://example.test",
        client=http_client,
        max_retries=2,
        sleeper=sleeps.append,
    )

    assert client.server_time_ms() == 1_757_005_200_000
    assert attempts == 2
    assert sleeps == [0.0]
