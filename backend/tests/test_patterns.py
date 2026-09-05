from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.market_data.models import Candle
from app.patterns.engine import detect_patterns, detect_pivots


def candle(
    index: int,
    *,
    high: float,
    low: float,
    close: float | None = None,
) -> Candle:
    open_time = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(days=index)
    value = close if close is not None else (high + low) / 2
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


def test_pivot_confirmation_is_delayed_by_right_bars() -> None:
    rows = [
        candle(index, high=100 + (10 if index == 3 else 0), low=90)
        for index in range(7)
    ]
    pivots = detect_pivots(rows, left=3, right=3)
    high = next(item for item in pivots if item.kind == "high")
    assert high.pivot_time == rows[3].open_time
    assert high.confirmed_at == rows[6].open_time


def test_double_top_confirms_only_after_neckline_break() -> None:
    highs = [100, 101, 103, 110, 104, 101, 100, 102, 103, 108.5, 103, 99, 96, 94]
    lows = [95, 96, 97, 100, 96, 93, 90, 94, 97, 100, 96, 92, 88, 87]
    rows = [
        candle(index, high=high, low=low, close=(89 if index == 12 else None))
        for index, (high, low) in enumerate(zip(highs, lows, strict=True))
    ]
    pivots = detect_pivots(rows, left=1, right=1)
    patterns = detect_patterns(rows, pivots)
    matches = [item for item in patterns if item.pattern_type == "double_top"]
    assert matches
    assert matches[0].confirmed_at is not None
    assert matches[0].confirmed_at >= matches[0].detected_at
