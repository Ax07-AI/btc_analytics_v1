from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.events.engine import detect_events
from app.indicators.domain import IndicatorPoint
from app.indicators.registry import INDICATOR_KEYS
from app.market_data.models import Candle


def _candle(
    index: int, close: float, high: float | None = None, low: float | None = None
) -> Candle:
    time = datetime(2024, 1, 1, tzinfo=UTC) + timedelta(days=index)
    return Candle(
        source="binance_spot",
        symbol="BTCUSDC",
        timeframe="1d",
        open_time=time,
        close_time=time + timedelta(days=1) - timedelta(milliseconds=1),
        open=Decimal(str(close)),
        high=Decimal(str(high if high is not None else close + 1)),
        low=Decimal(str(low if low is not None else close - 1)),
        close=Decimal(str(close)),
        volume=Decimal("100"),
        quote_volume=Decimal("10000"),
        trade_count=1,
        taker_buy_base_volume=Decimal("50"),
        taker_buy_quote_volume=Decimal("5000"),
        is_closed=True,
        provenance="native",
    )


def _point(index: int, **updates: float | None) -> IndicatorPoint:
    values = {key: None for key in INDICATOR_KEYS}
    values.update(updates)
    return IndicatorPoint(
        source="binance_spot",
        symbol="BTCUSDC",
        timeframe="1d",
        open_time=datetime(2024, 1, 1, tzinfo=UTC) + timedelta(days=index),
        candle_provenance="native",
        values=values,
    )


def test_detects_ema_rsi_macd_and_volume_events() -> None:
    previous = _point(
        0,
        ema_20=99.0,
        ema_50=100.0,
        rsi_14=49.0,
        macd_12_26_9=-1.0,
        macd_signal_12_26_9=0.0,
        macd_hist_12_26_9=-1.0,
        volume_ratio_20=1.0,
    )
    current = _point(
        1,
        ema_20=101.0,
        ema_50=100.0,
        rsi_14=51.0,
        macd_12_26_9=1.0,
        macd_signal_12_26_9=0.0,
        macd_hist_12_26_9=1.0,
        volume_ratio_20=1.6,
    )
    events = list(detect_events(_candle(1, 101), current, _candle(0, 99), previous))
    types = {event.event_type for event in events}
    assert "ema_20_cross_50_up" in types
    assert "rsi_cross_50_up" in types
    assert "macd_cross_up" in types
    assert "macd_hist_zero_up" in types
    assert "volume_spike_20" in types


def test_donchian_break_uses_previous_channel() -> None:
    previous = _point(0, donchian_upper_20=110.0, donchian_lower_20=90.0)
    current = _point(1, donchian_upper_20=110.0, donchian_lower_20=90.0)
    events = list(
        detect_events(_candle(1, 105, high=112, low=100), current, _candle(0, 104), previous)
    )
    assert "donchian_high_break" in {event.event_type for event in events}
