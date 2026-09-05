from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.market_data.models import Candle
from app.pattern_calibration.engine import calibrate_pattern_candidates
from app.pattern_calibration.registry import PIVOT_SOURCE_P5, PIVOT_SOURCE_ZIGZAG
from app.patterns.domain import PivotPoint

START = datetime(2026, 1, 1, tzinfo=UTC)


def _candle(
    index: int,
    close: float,
    *,
    high: float | None = None,
    low: float | None = None,
) -> Candle:
    open_time = START + timedelta(days=index)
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


def _rows() -> list[Candle]:
    rows: list[Candle] = []
    for index in range(55):
        close = 80 + index * 0.7 if index < 30 else 101
        rows.append(_candle(index, close))
    rows[30] = _candle(30, 105, high=110, low=104)
    rows[35] = _candle(35, 97, high=99, low=95)
    rows[42] = _candle(42, 105, high=109.5, low=104)
    rows[45] = _candle(45, 93, high=96, low=92)
    return rows


def _pivot(rows: list[Candle], index: int, kind: str, price: float) -> PivotPoint:
    return PivotPoint(
        kind=kind,  # type: ignore[arg-type]
        pivot_time=rows[index].open_time,
        confirmed_at=rows[index + 3].open_time,
        price=Decimal(str(price)),
        candle_provenance="native",
        candle_index=index,
    )


def test_calibration_compares_same_rules_across_pivot_sources() -> None:
    rows = _rows()
    p5 = [
        _pivot(rows, 30, "high", 110),
        _pivot(rows, 35, "low", 95),
        _pivot(rows, 42, "high", 109.5),
    ]
    zigzag = [
        _pivot(rows, 30, "high", 110),
        _pivot(rows, 35, "low", 95),
        _pivot(rows, 42, "high", 120),
    ]

    diagnostics = calibrate_pattern_candidates(
        rows,
        p5_pivots=p5,
        zigzag_pivots=zigzag,
    )

    p5_row = next(item for item in diagnostics if item.pivot_source == PIVOT_SOURCE_P5)
    zigzag_row = next(
        item for item in diagnostics if item.pivot_source == PIVOT_SOURCE_ZIGZAG
    )
    assert p5_row.accepted is True
    assert p5_row.pattern_type == "double_top"
    assert p5_row.rejection_reasons == []
    assert zigzag_row.accepted is False
    assert "outer_levels_too_far_apart" in zigzag_row.rejection_reasons


def test_candidate_detection_time_uses_latest_pivot_confirmation() -> None:
    rows = _rows()
    p5 = [
        _pivot(rows, 30, "high", 110),
        _pivot(rows, 35, "low", 95),
        _pivot(rows, 42, "high", 109.5),
    ]
    diagnostics = calibrate_pattern_candidates(rows, p5_pivots=p5, zigzag_pivots=[])
    candidate = diagnostics[0]
    assert candidate.detected_at == rows[45].open_time
    assert candidate.end_time == rows[42].open_time


def test_calibration_flags_lifecycle_transition_before_pivot_detection() -> None:
    rows = _rows()
    rows[43] = _candle(43, 93, high=96, low=92)
    p5 = [
        _pivot(rows, 30, "high", 110),
        _pivot(rows, 35, "low", 95),
        _pivot(rows, 42, "high", 109.5),
    ]

    diagnostics = calibrate_pattern_candidates(rows, p5_pivots=p5, zigzag_pivots=[])
    candidate = diagnostics[0]

    assert candidate.accepted is True
    assert "lifecycle_transition_before_candidate_detection" in candidate.diagnostic_flags
