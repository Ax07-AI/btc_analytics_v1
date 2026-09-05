from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.market_data.models import Candle
from app.zigzag.engine import detect_zigzag_swings

START = datetime(2026, 1, 1, tzinfo=UTC)


def _candle(index: int, *, high: float, low: float, close: float | None = None) -> Candle:
    value = close if close is not None else (high + low) / 2
    open_time = START + timedelta(days=index)
    return Candle(
        source="binance_spot",
        symbol="BTCUSDC",
        timeframe="1d",
        open_time=open_time,
        close_time=open_time + timedelta(days=1) - timedelta(milliseconds=1),
        open=Decimal(str(value)),
        high=Decimal(str(high)),
        low=Decimal(str(low)),
        close=Decimal(str(value)),
        volume=Decimal("1"),
        quote_volume=Decimal("1"),
        trade_count=1,
        taker_buy_base_volume=Decimal("0.5"),
        taker_buy_quote_volume=Decimal("0.5"),
        is_closed=True,
        provenance="native",
    )


def test_zigzag_confirms_alternating_swings_after_reversal() -> None:
    candles = [
        _candle(0, high=100, low=98),
        _candle(1, high=101, low=99),
        _candle(2, high=102, low=100),
        _candle(3, high=105, low=103),
        _candle(4, high=104, low=102),
        _candle(5, high=103, low=99),
        _candle(6, high=102, low=100),
        _candle(7, high=104, low=101),
    ]

    swings = detect_zigzag_swings(candles, atr_period=2, reversal_atr=1.0)

    assert [swing.kind for swing in swings[:3]] == ["low", "high", "low"]
    assert swings[0].pivot_time == candles[1].open_time
    assert swings[0].confirmed_at == candles[3].open_time
    assert swings[1].pivot_time == candles[3].open_time
    assert swings[1].confirmed_at == candles[4].open_time
    assert swings[2].pivot_time == candles[5].open_time
    assert swings[2].confirmed_at == candles[7].open_time
    assert all(swing.confirmed_at > swing.pivot_time for swing in swings[:3])


def test_new_extreme_is_not_confirmed_on_same_ohlc_candle() -> None:
    candles = [
        _candle(0, high=100, low=98),
        _candle(1, high=101, low=99),
        _candle(2, high=103, low=100),
        _candle(3, high=105, low=103),
        _candle(4, high=110, low=100),
        _candle(5, high=109, low=106),
        _candle(6, high=109, low=103),
    ]

    swings = detect_zigzag_swings(candles, atr_period=2, reversal_atr=1.0)
    high = next(swing for swing in swings if swing.kind == "high")

    assert high.pivot_time == candles[4].open_time
    assert high.confirmed_at == candles[6].open_time


def test_swings_keep_pivot_and_confirmation_provenance_separate() -> None:
    candles = [
        _candle(0, high=100, low=98),
        _candle(1, high=101, low=99),
        _candle(2, high=103, low=100),
        _candle(3, high=105, low=103),
        _candle(4, high=104, low=102),
    ]
    candles[3].provenance = "synthetic_proxy"

    swings = detect_zigzag_swings(candles, atr_period=2, reversal_atr=1.0)
    high = next(swing for swing in swings if swing.kind == "high")

    assert high.candle_provenance == "synthetic_proxy"
    assert high.confirmation_candle_provenance == "native"
