from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.market_data.models import Candle
from app.patterns.domain import PivotPoint
from app.patterns.engine import detect_patterns
from app.patterns.registry import PATTERN_REGISTRY_VERSION


def _candle(
    index: int,
    *,
    close: float,
    high: float | None = None,
    low: float | None = None,
) -> Candle:
    open_time = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(days=index)
    return Candle(
        source="binance_spot",
        symbol="BTCUSDC",
        timeframe="1d",
        open_time=open_time,
        close_time=open_time + timedelta(days=1) - timedelta(milliseconds=1),
        open=Decimal(str(close)),
        high=Decimal(str(high if high is not None else close + 1)),
        low=Decimal(str(low if low is not None else close - 1)),
        close=Decimal(str(close)),
        volume=Decimal("100"),
        quote_volume=Decimal("100"),
        trade_count=1,
        taker_buy_base_volume=Decimal("50"),
        taker_buy_quote_volume=Decimal("50"),
        is_closed=True,
        provenance="native",
    )


def _pivot(rows: list[Candle], index: int, kind: str, price: float) -> PivotPoint:
    return PivotPoint(
        kind=kind,  # type: ignore[arg-type]
        pivot_time=rows[index].open_time,
        confirmed_at=rows[min(index + 3, len(rows) - 1)].open_time,
        price=Decimal(str(price)),
        candle_provenance="native",
        candle_index=index,
    )


def test_registry_is_v2() -> None:
    assert PATTERN_REGISTRY_VERSION == "p5.v2"


def test_double_top_requires_prior_uptrend_when_history_is_available() -> None:
    rows = [_candle(index, close=100) for index in range(60)]
    rows[35] = _candle(35, close=100, high=110, low=99)
    rows[40] = _candle(40, close=100, high=101, low=95)
    rows[45] = _candle(45, close=100, high=109.5, low=99)
    rows[47] = _candle(47, close=94, high=96, low=93)
    pivots = [
        _pivot(rows, 35, "high", 110),
        _pivot(rows, 40, "low", 95),
        _pivot(rows, 45, "high", 109.5),
    ]

    patterns = detect_patterns(rows, pivots)
    assert not [item for item in patterns if item.pattern_type == "double_top"]


def test_pattern_metadata_exposes_quality_and_atr_normalized_geometry() -> None:
    rows: list[Candle] = []
    for index in range(50):
        close = 80 + index * 0.7 if index < 30 else 101
        rows.append(_candle(index, close=close))
    rows[30] = _candle(30, close=105, high=110, low=104)
    rows[35] = _candle(35, close=97, high=99, low=95)
    rows[42] = _candle(42, close=105, high=109.5, low=104)
    rows[45] = _candle(45, close=94, high=96, low=93)
    pivots = [
        _pivot(rows, 30, "high", 110),
        _pivot(rows, 35, "low", 95),
        _pivot(rows, 42, "high", 109.5),
    ]

    matches = [item for item in detect_patterns(rows, pivots) if item.pattern_type == "double_top"]
    assert matches
    metadata = matches[0].metadata
    assert 0 <= float(metadata["quality_score"]) <= 100
    assert float(metadata["level_mismatch_atr"]) >= 0
    assert float(metadata["depth_atr"]) > 0
    assert metadata["prior_trend"] == "up"


def test_confirmed_level_breakout_is_invalidated_on_reentry() -> None:
    rows: list[Candle] = []
    for index in range(55):
        close = 80 + index * 0.7 if index < 30 else 101
        rows.append(_candle(index, close=close))
    rows[30] = _candle(30, close=105, high=110, low=104)
    rows[35] = _candle(35, close=97, high=99, low=95)
    rows[42] = _candle(42, close=105, high=109.5, low=104)
    rows[45] = _candle(45, close=93, high=96, low=92)
    rows[46] = _candle(46, close=98, high=99, low=96)
    pivots = [
        _pivot(rows, 30, "high", 110),
        _pivot(rows, 35, "low", 95),
        _pivot(rows, 42, "high", 109.5),
    ]

    match = next(
        item for item in detect_patterns(rows, pivots) if item.pattern_type == "double_top"
    )
    assert match.confirmed_at == rows[45].open_time
    assert match.status == "invalidated"
    assert match.invalidated_at == rows[46].open_time
