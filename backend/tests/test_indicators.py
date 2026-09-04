from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.indicators.engine import compute_indicator_rows
from app.indicators.registry import INDICATOR_BY_KEY, REGISTRY_VERSION
from app.market_data.models import Candle


def candle(index: int, close: float, *, volume: float = 100.0) -> Candle:
    open_time = datetime(2024, 1, 1, tzinfo=UTC) + timedelta(days=index)
    return Candle(
        source="binance_spot",
        symbol="BTCUSDC",
        timeframe="1d",
        open_time=open_time,
        close_time=open_time + timedelta(days=1) - timedelta(milliseconds=1),
        open=Decimal(str(close - 0.5)),
        high=Decimal(str(close + 1.0)),
        low=Decimal(str(close - 1.0)),
        close=Decimal(str(close)),
        volume=Decimal(str(volume)),
        quote_volume=Decimal(str(volume * close)),
        trade_count=10,
        taker_buy_base_volume=Decimal(str(volume / 2)),
        taker_buy_quote_volume=Decimal(str(volume * close / 2)),
        is_closed=True,
        provenance="native",
    )


def test_registry_contains_expected_families() -> None:
    assert REGISTRY_VERSION == "p4.v1"
    for key in (
        "ema_20",
        "ema_200",
        "rsi_14",
        "macd_12_26_9",
        "atr_14",
        "bb_upper_20_2",
        "adx_14",
        "mfi_14",
        "cmf_20",
        "donchian_upper_20",
        "rolling_vwap_20",
    ):
        assert key in INDICATOR_BY_KEY


def test_indicator_engine_warmup_and_trend_values() -> None:
    candles = [candle(index, 100.0 + index) for index in range(260)]
    rows = list(compute_indicator_rows(iter(candles)))

    assert len(rows) == 260
    _, point_19 = rows[19]
    _, point_199 = rows[199]
    _, last = rows[-1]

    assert point_19.values["sma_20"] == pytest.approx(109.5)
    assert point_19.values["ema_20"] == pytest.approx(109.5)
    assert point_199.values["sma_200"] == pytest.approx(199.5)
    assert point_199.values["ema_200"] == pytest.approx(199.5)
    assert last.values["rsi_14"] == pytest.approx(100.0)
    assert last.values["roc_12"] == pytest.approx((359.0 / 347.0 - 1.0) * 100.0)
    assert last.values["atr_14"] is not None
    assert last.values["adx_14"] == pytest.approx(100.0)
    assert last.values["donchian_upper_20"] == pytest.approx(359.0)
    assert last.values["donchian_lower_20"] == pytest.approx(338.0)


def test_indicator_engine_keeps_candle_provenance() -> None:
    item = candle(0, 100.0)
    item.provenance = "synthetic_proxy"
    item.source_symbol = "BTCBUSD"
    _, point = next(compute_indicator_rows(iter([item])))
    assert point.candle_provenance == "synthetic_proxy"
