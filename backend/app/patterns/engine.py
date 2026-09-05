from collections.abc import Iterable, Sequence
from datetime import datetime
from decimal import Decimal
from hashlib import sha1
from math import sqrt
from statistics import fmean

from app.market_data.models import Candle
from app.patterns.domain import (
    PatternDirection,
    PatternOccurrence,
    PatternStatus,
    PatternTransitionPoint,
    PivotPoint,
)
from app.patterns.registry import (
    BREAKOUT_BUFFER_ATR,
    DOUBLE_MAX_LEVEL_MISMATCH_ATR,
    DOUBLE_MAX_SPACING_BARS,
    DOUBLE_MIN_DEPTH_ATR,
    DOUBLE_MIN_SPACING_BARS,
    GEOMETRY_CHANNEL_MAX_WIDTH_RATIO,
    GEOMETRY_CHANNEL_MIN_WIDTH_RATIO,
    GEOMETRY_FLAT_SLOPE_ATR_PER_BAR,
    GEOMETRY_MAX_APEX_MULTIPLE,
    GEOMETRY_MAX_CONVERGENCE_RATIO,
    GEOMETRY_MAX_DURATION_BARS,
    GEOMETRY_MAX_LINE_ERROR_ATR,
    GEOMETRY_MIN_DURATION_BARS,
    GEOMETRY_MIN_WIDTH_ATR,
    GEOMETRY_PARALLEL_SLOPE_ATR_PER_BAR,
    HS_MAX_NECKLINE_MISMATCH_ATR,
    HS_MAX_SHOULDER_MISMATCH_ATR,
    HS_MAX_TIME_SYMMETRY,
    HS_MIN_HEAD_PROMINENCE_ATR,
    HS_MIN_TIME_SYMMETRY,
    MAX_LOOKAHEAD_MAX_BARS,
    MAX_LOOKAHEAD_MIN_BARS,
    OVERLAP_SUPPRESSION_RATIO,
    PIVOT_ATR_PERIOD,
    PIVOT_MIN_PROMINENCE_ATR,
    PIVOT_MIN_SEPARATION_BARS,
    POST_CONFIRM_INVALIDATION_MAX_BARS,
    POST_CONFIRM_INVALIDATION_MIN_BARS,
    PRIOR_TREND_LOOKBACK,
    PRIOR_TREND_MIN_BARS,
    PRIOR_TREND_MIN_DISPLACEMENT_ATR,
)

EPSILON = 1e-12


def detect_pivots(
    candles: Sequence[Candle],
    *,
    left: int = 3,
    right: int = 3,
) -> list[PivotPoint]:
    """Detect causal local extrema and discard weak micro-noise.

    A visual extremum at index i is only usable at i + right. The prominence
    filter is bounded to the same confirmation window, so it does not introduce
    any additional future look-ahead.
    """
    if len(candles) < left + right + 1:
        return []

    atr = _atr_series(candles, PIVOT_ATR_PERIOD)
    raw: list[PivotPoint] = []
    for index in range(left, len(candles) - right):
        candle = candles[index]
        left_rows = candles[index - left : index]
        right_rows = candles[index + 1 : index + right + 1]
        neighbors = (*left_rows, *right_rows)
        atr_value = max(atr[index], EPSILON)

        if all(candle.high > row.high for row in neighbors):
            left_base = min(float(row.low) for row in candles[index - left : index + 1])
            right_base = min(float(row.low) for row in candles[index : index + right + 1])
            prominence = float(candle.high) - max(left_base, right_base)
            if prominence / atr_value >= PIVOT_MIN_PROMINENCE_ATR:
                raw.append(
                    PivotPoint(
                        kind="high",
                        pivot_time=candle.open_time,
                        confirmed_at=candles[index + right].open_time,
                        price=candle.high,
                        candle_provenance=candle.provenance,
                        candle_index=index,
                    )
                )

        if all(candle.low < row.low for row in neighbors):
            left_cap = max(float(row.high) for row in candles[index - left : index + 1])
            right_cap = max(float(row.high) for row in candles[index : index + right + 1])
            prominence = min(left_cap, right_cap) - float(candle.low)
            if prominence / atr_value >= PIVOT_MIN_PROMINENCE_ATR:
                raw.append(
                    PivotPoint(
                        kind="low",
                        pivot_time=candle.open_time,
                        confirmed_at=candles[index + right].open_time,
                        price=candle.low,
                        candle_provenance=candle.provenance,
                        candle_index=index,
                    )
                )

    return _compress_nearby_pivots(raw)


def detect_patterns(
    candles: Sequence[Candle],
    pivots: Sequence[PivotPoint],
) -> list[PatternOccurrence]:
    if not candles or not pivots:
        return []

    atr = _atr_series(candles, PIVOT_ATR_PERIOD)
    alternating = _alternating_pivots(pivots)
    candidates: list[PatternOccurrence] = []

    for index in range(len(alternating)):
        if index >= 2:
            occurrence = _detect_double(
                candles,
                atr,
                alternating[index - 2 : index + 1],
            )
            if occurrence is not None:
                candidates.append(occurrence)
        if index >= 4:
            occurrence = _detect_head_shoulders(
                candles,
                atr,
                alternating[index - 4 : index + 1],
            )
            if occurrence is not None:
                candidates.append(occurrence)
        if index >= 5:
            occurrence = _detect_geometry(
                candles,
                atr,
                alternating[index - 5 : index + 1],
            )
            if occurrence is not None:
                candidates.append(occurrence)

    return _suppress_causal_duplicates(candidates)


def _compress_nearby_pivots(pivots: Sequence[PivotPoint]) -> list[PivotPoint]:
    result: list[PivotPoint] = []
    for pivot in sorted(pivots, key=lambda item: (item.candle_index, item.kind)):
        if not result:
            result.append(pivot)
            continue
        previous = result[-1]
        if (
            previous.kind == pivot.kind
            and pivot.candle_index - previous.candle_index < PIVOT_MIN_SEPARATION_BARS
        ):
            more_extreme = (
                pivot.price > previous.price
                if pivot.kind == "high"
                else pivot.price < previous.price
            )
            if more_extreme:
                result[-1] = pivot
            continue
        result.append(pivot)
    return result


def _alternating_pivots(pivots: Sequence[PivotPoint]) -> list[PivotPoint]:
    result: list[PivotPoint] = []
    for pivot in sorted(pivots, key=lambda item: (item.candle_index, item.confirmed_at)):
        if not result or result[-1].kind != pivot.kind:
            result.append(pivot)
            continue
        previous = result[-1]
        more_extreme = (
            pivot.price > previous.price
            if pivot.kind == "high"
            else pivot.price < previous.price
        )
        if more_extreme:
            result[-1] = pivot
    return result


def _detect_double(
    candles: Sequence[Candle],
    atr: Sequence[float],
    pivots: Sequence[PivotPoint],
) -> PatternOccurrence | None:
    kinds = tuple(item.kind for item in pivots)
    if kinds not in {("high", "low", "high"), ("low", "high", "low")}:
        return None

    bearish = kinds[0] == "high"
    direction: PatternDirection = "down" if bearish else "up"
    expected_trend = "up" if bearish else "down"
    pattern_type = "double_top" if bearish else "double_bottom"

    spacing = pivots[2].candle_index - pivots[0].candle_index
    if spacing < DOUBLE_MIN_SPACING_BARS or spacing > DOUBLE_MAX_SPACING_BARS:
        return None

    atr_ref = _atr_reference(atr, [item.candle_index for item in pivots])
    outer_mean = (float(pivots[0].price) + float(pivots[2].price)) / 2
    mismatch_atr = abs(float(pivots[0].price) - float(pivots[2].price)) / atr_ref
    if mismatch_atr > DOUBLE_MAX_LEVEL_MISMATCH_ATR:
        return None

    neckline = float(pivots[1].price)
    depth = (outer_mean - neckline) if bearish else (neckline - outer_mean)
    depth_atr = depth / atr_ref
    if depth_atr < DOUBLE_MIN_DEPTH_ATR:
        return None

    trend_direction, trend_strength_atr, trend_slope_atr = _prior_trend(
        candles,
        atr,
        pivots[0].candle_index,
    )
    if trend_direction not in {expected_trend, "unknown"}:
        return None

    invalidation_level = (
        max(float(pivots[0].price), float(pivots[2].price))
        if bearish
        else min(float(pivots[0].price), float(pivots[2].price))
    )
    quality = _quality_score(
        (
            1 - mismatch_atr / DOUBLE_MAX_LEVEL_MISMATCH_ATR,
            min(depth_atr / 3.0, 1.0),
            _trend_quality(trend_direction, trend_strength_atr, expected_trend),
            _spacing_quality(spacing, DOUBLE_MIN_SPACING_BARS, DOUBLE_MAX_SPACING_BARS),
        ),
        (0.35, 0.30, 0.20, 0.15),
    )
    metadata: dict[str, float | str | None] = {
        "quality_score": quality,
        "level_mismatch_atr": mismatch_atr,
        "depth_atr": depth_atr,
        "spacing_bars": float(spacing),
        "prior_trend": trend_direction,
        "prior_trend_strength_atr": trend_strength_atr,
        "prior_trend_slope_atr_per_bar": trend_slope_atr,
        "invalidation_level": invalidation_level,
        "methodology": "p5.v2_atr_extrema",
    }
    return _finalize_level_pattern(
        candles,
        atr,
        pivots,
        pattern_type=pattern_type,
        family="reversal",
        direction=direction,
        neckline=neckline,
        invalidation_level=invalidation_level,
        metadata=metadata,
    )


def _detect_head_shoulders(
    candles: Sequence[Candle],
    atr: Sequence[float],
    pivots: Sequence[PivotPoint],
) -> PatternOccurrence | None:
    kinds = tuple(item.kind for item in pivots)
    if kinds not in {
        ("high", "low", "high", "low", "high"),
        ("low", "high", "low", "high", "low"),
    }:
        return None

    bearish = kinds[0] == "high"
    direction: PatternDirection = "down" if bearish else "up"
    expected_trend = "up" if bearish else "down"
    pattern_type = "head_shoulders" if bearish else "inverse_head_shoulders"
    atr_ref = _atr_reference(atr, [item.candle_index for item in pivots])

    left = float(pivots[0].price)
    head = float(pivots[2].price)
    right = float(pivots[4].price)
    shoulder_mismatch_atr = abs(left - right) / atr_ref
    if shoulder_mismatch_atr > HS_MAX_SHOULDER_MISMATCH_ATR:
        return None

    neckline_mismatch_atr = abs(float(pivots[1].price) - float(pivots[3].price)) / atr_ref
    if neckline_mismatch_atr > HS_MAX_NECKLINE_MISMATCH_ATR:
        return None

    shoulder_reference = max(left, right) if bearish else min(left, right)
    head_prominence = (head - shoulder_reference) if bearish else (shoulder_reference - head)
    head_prominence_atr = head_prominence / atr_ref
    if head_prominence_atr < HS_MIN_HEAD_PROMINENCE_ATR:
        return None

    left_duration = pivots[2].candle_index - pivots[0].candle_index
    right_duration = pivots[4].candle_index - pivots[2].candle_index
    if left_duration <= 0 or right_duration <= 0:
        return None
    time_symmetry = left_duration / right_duration
    if time_symmetry < HS_MIN_TIME_SYMMETRY or time_symmetry > HS_MAX_TIME_SYMMETRY:
        return None

    trend_direction, trend_strength_atr, trend_slope_atr = _prior_trend(
        candles,
        atr,
        pivots[0].candle_index,
    )
    if trend_direction not in {expected_trend, "unknown"}:
        return None

    symmetry_quality = min(time_symmetry, 1 / time_symmetry)
    quality = _quality_score(
        (
            1 - shoulder_mismatch_atr / HS_MAX_SHOULDER_MISMATCH_ATR,
            1 - neckline_mismatch_atr / HS_MAX_NECKLINE_MISMATCH_ATR,
            min(head_prominence_atr / 2.5, 1.0),
            symmetry_quality,
            _trend_quality(trend_direction, trend_strength_atr, expected_trend),
        ),
        (0.23, 0.17, 0.25, 0.15, 0.20),
    )
    metadata: dict[str, float | str | None] = {
        "quality_score": quality,
        "shoulder_mismatch_atr": shoulder_mismatch_atr,
        "neckline_mismatch_atr": neckline_mismatch_atr,
        "head_prominence_atr": head_prominence_atr,
        "time_symmetry_ratio": time_symmetry,
        "prior_trend": trend_direction,
        "prior_trend_strength_atr": trend_strength_atr,
        "prior_trend_slope_atr_per_bar": trend_slope_atr,
        "methodology": "p5.v2_atr_extrema",
    }
    return _finalize_sloped_neckline(
        candles,
        atr,
        pivots,
        pattern_type=pattern_type,
        direction=direction,
        metadata=metadata,
    )


def _detect_geometry(
    candles: Sequence[Candle],
    atr: Sequence[float],
    pivots: Sequence[PivotPoint],
) -> PatternOccurrence | None:
    highs = [item for item in pivots if item.kind == "high"]
    lows = [item for item in pivots if item.kind == "low"]
    if len(highs) != 3 or len(lows) != 3:
        return None

    start_index = min(item.candle_index for item in pivots)
    end_index = max(item.candle_index for item in pivots)
    duration = end_index - start_index
    if duration < GEOMETRY_MIN_DURATION_BARS or duration > GEOMETRY_MAX_DURATION_BARS:
        return None

    atr_ref = _atr_reference(atr, [item.candle_index for item in pivots])
    high_slope, high_intercept = _fit(highs)
    low_slope, low_intercept = _fit(lows)
    high_error_atr = _fit_error_atr(highs, high_slope, high_intercept, atr_ref)
    low_error_atr = _fit_error_atr(lows, low_slope, low_intercept, atr_ref)
    if max(high_error_atr, low_error_atr) > GEOMETRY_MAX_LINE_ERROR_ATR:
        return None

    upper_start = high_slope * start_index + high_intercept
    lower_start = low_slope * start_index + low_intercept
    upper_end = high_slope * end_index + high_intercept
    lower_end = low_slope * end_index + low_intercept
    width_start = upper_start - lower_start
    width_end = upper_end - lower_end
    if width_start <= 0 or width_end <= 0:
        return None
    if min(width_start, width_end) / atr_ref < GEOMETRY_MIN_WIDTH_ATR:
        return None

    width_ratio = width_end / width_start
    high_slope_atr = high_slope / atr_ref
    low_slope_atr = low_slope / atr_ref
    classification = _classify_geometry(
        high_slope_atr,
        low_slope_atr,
        width_ratio,
    )
    if classification is None:
        return None
    pattern_type, family, converging = classification

    apex_index: float | None = None
    if converging:
        slope_delta = high_slope - low_slope
        if abs(slope_delta) <= EPSILON:
            return None
        apex_index = (low_intercept - high_intercept) / slope_delta
        if apex_index <= end_index + 1:
            return None
        if apex_index > end_index + duration * GEOMETRY_MAX_APEX_MULTIPLE:
            return None

    line_quality = 1 - max(high_error_atr, low_error_atr) / GEOMETRY_MAX_LINE_ERROR_ATR
    if converging:
        shape_quality = 1 - min(width_ratio / GEOMETRY_MAX_CONVERGENCE_RATIO, 1.0)
    else:
        shape_quality = 1 - min(abs(1 - width_ratio) / 0.35, 1.0)
    duration_quality = min(duration / 30.0, 1.0)
    touch_spacing_quality = _touch_spacing_quality(pivots)
    quality = _quality_score(
        (line_quality, shape_quality, duration_quality, touch_spacing_quality),
        (0.40, 0.30, 0.15, 0.15),
    )

    formation_metadata: dict[str, float | str | None] = {
        "quality_score": quality,
        "high_slope_atr_per_bar": high_slope_atr,
        "low_slope_atr_per_bar": low_slope_atr,
        "high_line_error_atr": high_error_atr,
        "low_line_error_atr": low_error_atr,
        "width_start_atr": width_start / atr_ref,
        "width_end_atr": width_end / atr_ref,
        "width_ratio": width_ratio,
        "duration_bars": float(duration),
        "apex_index": apex_index,
        "methodology": "p5.v2_atr_extrema",
    }

    detected_at = max(item.confirmed_at for item in pivots)
    transitions = [_transition("forming", detected_at, _provenance(pivots), {})]
    status: PatternStatus = "forming"
    confirmed_at: datetime | None = None
    failed_at: datetime | None = None
    invalidated_at: datetime | None = None
    breakout_level: Decimal | None = None
    breakout_direction: PatternDirection = "neutral"
    confirmation_index: int | None = None

    first_future = end_index + 1
    horizon = min(len(candles), first_future + _lookahead_bars(duration))
    if apex_index is not None:
        horizon = min(horizon, max(first_future, int(apex_index) + 1))

    for index in range(first_future, horizon):
        upper = high_slope * index + high_intercept
        lower = low_slope * index + low_intercept
        if upper <= lower:
            status = "failed"
            failed_at = candles[index].open_time
            transitions.append(
                _transition(
                    "failed",
                    failed_at,
                    candles[index].provenance,
                    {"reason": "bounds_crossed"},
                )
            )
            break

        close = float(candles[index].close)
        buffer = BREAKOUT_BUFFER_ATR * max(atr[index], EPSILON)
        if close > upper + buffer:
            status = "confirmed"
            confirmed_at = candles[index].open_time
            confirmation_index = index
            breakout_level = Decimal(str(upper))
            breakout_direction = "up"
            transitions.append(
                _transition(
                    "confirmed",
                    confirmed_at,
                    candles[index].provenance,
                    {
                        "breakout_direction": "up",
                        "breakout_level": upper,
                        "breakout_strength_atr": (close - upper) / max(atr[index], EPSILON),
                        "volume_ratio_20": _volume_ratio(candles, index),
                    },
                )
            )
            break
        if close < lower - buffer:
            status = "confirmed"
            confirmed_at = candles[index].open_time
            confirmation_index = index
            breakout_level = Decimal(str(lower))
            breakout_direction = "down"
            transitions.append(
                _transition(
                    "confirmed",
                    confirmed_at,
                    candles[index].provenance,
                    {
                        "breakout_direction": "down",
                        "breakout_level": lower,
                        "breakout_strength_atr": (lower - close) / max(atr[index], EPSILON),
                        "volume_ratio_20": _volume_ratio(candles, index),
                    },
                )
            )
            break
    else:
        if horizon < len(candles):
            status = "failed"
            failed_at = candles[horizon - 1].open_time
            transitions.append(
                _transition(
                    "failed",
                    failed_at,
                    candles[horizon - 1].provenance,
                    {"reason": "timeout"},
                )
            )

    if status == "confirmed" and confirmation_index is not None:
        invalidated_at = _geometry_invalidation(
            candles,
            atr,
            confirmation_index,
            high_slope,
            high_intercept,
            low_slope,
            low_intercept,
            breakout_direction,
            duration,
        )
        if invalidated_at is not None:
            invalidation_candle = next(row for row in candles if row.open_time == invalidated_at)
            status = "invalidated"
            transitions.append(
                _transition(
                    "invalidated",
                    invalidated_at,
                    invalidation_candle.provenance,
                    {
                        "reason": "breakout_reentered_structure",
                        "breakout_direction": breakout_direction,
                    },
                )
            )

    segments = [
        _segment(
            "upper",
            candles[min(item.candle_index for item in highs)].open_time,
            high_slope * min(item.candle_index for item in highs) + high_intercept,
            candles[end_index].open_time,
            upper_end,
        ),
        _segment(
            "lower",
            candles[min(item.candle_index for item in lows)].open_time,
            low_slope * min(item.candle_index for item in lows) + low_intercept,
            candles[end_index].open_time,
            lower_end,
        ),
    ]
    formation_metadata["breakout_direction"] = breakout_direction
    return _occurrence(
        pivots,
        pattern_type=pattern_type,
        family=family,
        direction=breakout_direction,
        status=status,
        breakout_level=breakout_level,
        points=[_point(item) for item in pivots],
        segments=segments,
        transitions=transitions,
        confirmed_at=confirmed_at,
        failed_at=failed_at,
        invalidated_at=invalidated_at,
        metadata=formation_metadata,
    )


def _classify_geometry(
    high_slope_atr: float,
    low_slope_atr: float,
    width_ratio: float,
) -> tuple[str, str, bool] | None:
    flat = GEOMETRY_FLAT_SLOPE_ATR_PER_BAR
    parallel = GEOMETRY_PARALLEL_SLOPE_ATR_PER_BAR
    high_flat = abs(high_slope_atr) <= flat
    low_flat = abs(low_slope_atr) <= flat
    converging = width_ratio <= GEOMETRY_MAX_CONVERGENCE_RATIO
    stable_width = (
        GEOMETRY_CHANNEL_MIN_WIDTH_RATIO
        <= width_ratio
        <= GEOMETRY_CHANNEL_MAX_WIDTH_RATIO
    )

    if high_flat and low_flat and stable_width:
        return "range", "range", False
    if high_flat and low_slope_atr > flat and converging:
        return "ascending_triangle", "consolidation", True
    if high_slope_atr < -flat and low_flat and converging:
        return "descending_triangle", "consolidation", True
    if high_slope_atr < -flat and low_slope_atr > flat and converging:
        return "symmetrical_triangle", "consolidation", True

    if high_slope_atr > flat and low_slope_atr > flat:
        if abs(high_slope_atr - low_slope_atr) <= parallel and stable_width:
            return "ascending_channel", "channel", False
        if low_slope_atr > high_slope_atr + parallel / 2 and converging:
            return "rising_wedge", "consolidation", True

    if high_slope_atr < -flat and low_slope_atr < -flat:
        if abs(high_slope_atr - low_slope_atr) <= parallel and stable_width:
            return "descending_channel", "channel", False
        if high_slope_atr < low_slope_atr - parallel / 2 and converging:
            return "falling_wedge", "consolidation", True
    return None


def _finalize_level_pattern(
    candles: Sequence[Candle],
    atr: Sequence[float],
    pivots: Sequence[PivotPoint],
    *,
    pattern_type: str,
    family: str,
    direction: PatternDirection,
    neckline: float,
    invalidation_level: float,
    metadata: dict[str, float | str | None],
) -> PatternOccurrence:
    start_index = max(item.candle_index for item in pivots) + 1
    duration = pivots[-1].candle_index - pivots[0].candle_index
    detected_at = max(item.confirmed_at for item in pivots)
    transitions = [_transition("forming", detected_at, _provenance(pivots), {})]
    status: PatternStatus = "forming"
    confirmed_at: datetime | None = None
    failed_at: datetime | None = None
    invalidated_at: datetime | None = None
    confirmation_index: int | None = None
    horizon = min(len(candles), start_index + _lookahead_bars(duration))

    for index in range(start_index, horizon):
        close = float(candles[index].close)
        buffer = BREAKOUT_BUFFER_ATR * max(atr[index], EPSILON)
        if direction == "down":
            confirmed = close < neckline - buffer
            failed = close > invalidation_level + buffer
        else:
            confirmed = close > neckline + buffer
            failed = close < invalidation_level - buffer

        if confirmed:
            status = "confirmed"
            confirmed_at = candles[index].open_time
            confirmation_index = index
            transitions.append(
                _transition(
                    "confirmed",
                    confirmed_at,
                    candles[index].provenance,
                    {
                        "breakout_level": neckline,
                        "breakout_strength_atr": abs(close - neckline) / max(atr[index], EPSILON),
                        "volume_ratio_20": _volume_ratio(candles, index),
                    },
                )
            )
            break
        if failed:
            status = "failed"
            failed_at = candles[index].open_time
            transitions.append(
                _transition(
                    "failed",
                    failed_at,
                    candles[index].provenance,
                    {"reason": "structure_broken"},
                )
            )
            break

    if status == "confirmed" and confirmation_index is not None:
        invalidated_at = _level_reentry_invalidation(
            candles,
            atr,
            confirmation_index,
            direction,
            neckline,
            duration,
        )
        if invalidated_at is not None:
            invalidation_candle = next(row for row in candles if row.open_time == invalidated_at)
            status = "invalidated"
            transitions.append(
                _transition(
                    "invalidated",
                    invalidated_at,
                    invalidation_candle.provenance,
                    {"reason": "breakout_reentered_structure"},
                )
            )
    elif status == "forming" and horizon < len(candles):
        status = "failed"
        failed_at = candles[horizon - 1].open_time
        transitions.append(
            _transition("failed", failed_at, candles[horizon - 1].provenance, {"reason": "timeout"})
        )

    end_index = confirmation_index if confirmation_index is not None else pivots[-1].candle_index
    outline = _outline_segments(pivots)
    outline.append(
        _segment(
            "neckline",
            pivots[1].pivot_time,
            neckline,
            candles[end_index].open_time,
            neckline,
        )
    )
    return _occurrence(
        pivots,
        pattern_type=pattern_type,
        family=family,
        direction=direction,
        status=status,
        breakout_level=Decimal(str(neckline)),
        points=[_point(item) for item in pivots],
        segments=outline,
        transitions=transitions,
        confirmed_at=confirmed_at,
        failed_at=failed_at,
        invalidated_at=invalidated_at,
        metadata=metadata,
    )


def _finalize_sloped_neckline(
    candles: Sequence[Candle],
    atr: Sequence[float],
    pivots: Sequence[PivotPoint],
    *,
    pattern_type: str,
    direction: PatternDirection,
    metadata: dict[str, float | str | None],
) -> PatternOccurrence:
    slope, intercept = _fit([pivots[1], pivots[3]])
    start_index = max(item.candle_index for item in pivots) + 1
    duration = pivots[-1].candle_index - pivots[0].candle_index
    detected_at = max(item.confirmed_at for item in pivots)
    transitions = [_transition("forming", detected_at, _provenance(pivots), {})]
    status: PatternStatus = "forming"
    confirmed_at: datetime | None = None
    failed_at: datetime | None = None
    invalidated_at: datetime | None = None
    confirmation_index: int | None = None
    breakout_level: float | None = None
    head = float(pivots[2].price)
    horizon = min(len(candles), start_index + _lookahead_bars(duration))

    for index in range(start_index, horizon):
        neckline = slope * index + intercept
        close = float(candles[index].close)
        buffer = BREAKOUT_BUFFER_ATR * max(atr[index], EPSILON)
        if direction == "down":
            confirmed = close < neckline - buffer
            failed = close > head + buffer
        else:
            confirmed = close > neckline + buffer
            failed = close < head - buffer

        if confirmed:
            status = "confirmed"
            confirmed_at = candles[index].open_time
            confirmation_index = index
            breakout_level = neckline
            transitions.append(
                _transition(
                    "confirmed",
                    confirmed_at,
                    candles[index].provenance,
                    {
                        "breakout_level": neckline,
                        "breakout_strength_atr": abs(close - neckline) / max(atr[index], EPSILON),
                        "volume_ratio_20": _volume_ratio(candles, index),
                    },
                )
            )
            break
        if failed:
            status = "failed"
            failed_at = candles[index].open_time
            transitions.append(
                _transition(
                    "failed",
                    failed_at,
                    candles[index].provenance,
                    {"reason": "head_broken"},
                )
            )
            break

    if status == "confirmed" and confirmation_index is not None and breakout_level is not None:
        invalidated_at = _sloped_reentry_invalidation(
            candles,
            atr,
            confirmation_index,
            direction,
            slope,
            intercept,
            duration,
        )
        if invalidated_at is not None:
            invalidation_candle = next(row for row in candles if row.open_time == invalidated_at)
            status = "invalidated"
            transitions.append(
                _transition(
                    "invalidated",
                    invalidated_at,
                    invalidation_candle.provenance,
                    {"reason": "breakout_reentered_structure"},
                )
            )
    elif status == "forming" and horizon < len(candles):
        status = "failed"
        failed_at = candles[horizon - 1].open_time
        transitions.append(
            _transition("failed", failed_at, candles[horizon - 1].provenance, {"reason": "timeout"})
        )

    end_index = confirmation_index if confirmation_index is not None else pivots[-1].candle_index
    segments = _outline_segments(pivots)
    segments.append(
        _segment(
            "neckline",
            pivots[1].pivot_time,
            float(pivots[1].price),
            candles[end_index].open_time,
            slope * end_index + intercept,
        )
    )
    metadata["neckline_slope_atr_per_bar"] = slope / _atr_reference(
        atr,
        [pivots[1].candle_index, pivots[3].candle_index],
    )
    return _occurrence(
        pivots,
        pattern_type=pattern_type,
        family="reversal",
        direction=direction,
        status=status,
        breakout_level=Decimal(str(breakout_level)) if breakout_level is not None else None,
        points=[_point(item) for item in pivots],
        segments=segments,
        transitions=transitions,
        confirmed_at=confirmed_at,
        failed_at=failed_at,
        invalidated_at=invalidated_at,
        metadata=metadata,
    )


def _level_reentry_invalidation(
    candles: Sequence[Candle],
    atr: Sequence[float],
    confirmation_index: int,
    direction: PatternDirection,
    neckline: float,
    duration: int,
) -> datetime | None:
    end = min(len(candles), confirmation_index + 1 + _invalidation_bars(duration))
    for index in range(confirmation_index + 1, end):
        close = float(candles[index].close)
        buffer = BREAKOUT_BUFFER_ATR * max(atr[index], EPSILON)
        invalid = direction == "down" and close > neckline + buffer
        invalid = invalid or (direction == "up" and close < neckline - buffer)
        if invalid:
            return candles[index].open_time
    return None


def _sloped_reentry_invalidation(
    candles: Sequence[Candle],
    atr: Sequence[float],
    confirmation_index: int,
    direction: PatternDirection,
    slope: float,
    intercept: float,
    duration: int,
) -> datetime | None:
    end = min(len(candles), confirmation_index + 1 + _invalidation_bars(duration))
    for index in range(confirmation_index + 1, end):
        neckline = slope * index + intercept
        close = float(candles[index].close)
        buffer = BREAKOUT_BUFFER_ATR * max(atr[index], EPSILON)
        invalid = direction == "down" and close > neckline + buffer
        invalid = invalid or (direction == "up" and close < neckline - buffer)
        if invalid:
            return candles[index].open_time
    return None


def _geometry_invalidation(
    candles: Sequence[Candle],
    atr: Sequence[float],
    confirmation_index: int,
    high_slope: float,
    high_intercept: float,
    low_slope: float,
    low_intercept: float,
    breakout_direction: PatternDirection,
    duration: int,
) -> datetime | None:
    end = min(len(candles), confirmation_index + 1 + _invalidation_bars(duration))
    for index in range(confirmation_index + 1, end):
        upper = high_slope * index + high_intercept
        lower = low_slope * index + low_intercept
        close = float(candles[index].close)
        buffer = BREAKOUT_BUFFER_ATR * max(atr[index], EPSILON)
        invalid = breakout_direction == "up" and close < upper - buffer
        invalid = invalid or (breakout_direction == "down" and close > lower + buffer)
        if invalid:
            return candles[index].open_time
    return None


def _prior_trend(
    candles: Sequence[Candle],
    atr: Sequence[float],
    end_index: int,
) -> tuple[str, float, float]:
    available = min(PRIOR_TREND_LOOKBACK, end_index)
    if available < PRIOR_TREND_MIN_BARS:
        return "unknown", 0.0, 0.0
    start_index = end_index - available
    closes = [float(row.close) for row in candles[start_index : end_index + 1]]
    xs = list(range(len(closes)))
    slope, _ = _fit_xy(xs, closes)
    atr_ref = max(fmean(atr[start_index : end_index + 1]), EPSILON)
    displacement_atr = (closes[-1] - closes[0]) / atr_ref
    slope_atr = slope / atr_ref
    if displacement_atr >= PRIOR_TREND_MIN_DISPLACEMENT_ATR and slope_atr > 0:
        return "up", abs(displacement_atr), slope_atr
    if displacement_atr <= -PRIOR_TREND_MIN_DISPLACEMENT_ATR and slope_atr < 0:
        return "down", abs(displacement_atr), slope_atr
    return "flat", abs(displacement_atr), slope_atr


def _atr_series(candles: Sequence[Candle], period: int) -> list[float]:
    if not candles:
        return []
    true_ranges: list[float] = []
    previous_close: float | None = None
    for row in candles:
        high = float(row.high)
        low = float(row.low)
        close = float(row.close)
        if previous_close is None:
            true_range = high - low
        else:
            true_range = max(high - low, abs(high - previous_close), abs(low - previous_close))
        true_ranges.append(max(true_range, EPSILON))
        previous_close = close

    result: list[float] = []
    running = 0.0
    for index, value in enumerate(true_ranges):
        running += value
        if index >= period:
            running -= true_ranges[index - period]
        window = min(index + 1, period)
        result.append(max(running / window, EPSILON))
    return result


def _atr_reference(atr: Sequence[float], indices: Sequence[int]) -> float:
    values = [atr[index] for index in indices if 0 <= index < len(atr)]
    return max(fmean(values), EPSILON) if values else 1.0


def _volume_ratio(candles: Sequence[Candle], index: int, period: int = 20) -> float | None:
    start = max(0, index - period)
    previous = [float(row.volume) for row in candles[start:index]]
    if not previous:
        return None
    average = fmean(previous)
    if average <= EPSILON:
        return None
    return float(candles[index].volume) / average


def _fit(points: Sequence[PivotPoint]) -> tuple[float, float]:
    return _fit_xy(
        [float(item.candle_index) for item in points],
        [float(item.price) for item in points],
    )


def _fit_xy(xs: Sequence[float | int], ys: Sequence[float]) -> tuple[float, float]:
    x_values = [float(value) for value in xs]
    x_mean = fmean(x_values)
    y_mean = fmean(ys)
    denominator = sum((x - x_mean) ** 2 for x in x_values)
    if denominator <= EPSILON:
        return 0.0, y_mean
    numerator = sum((x - x_mean) * (y - y_mean) for x, y in zip(x_values, ys, strict=True))
    slope = numerator / denominator
    return slope, y_mean - slope * x_mean


def _fit_error_atr(
    points: Sequence[PivotPoint],
    slope: float,
    intercept: float,
    atr_ref: float,
) -> float:
    residuals = [
        float(item.price) - (slope * item.candle_index + intercept)
        for item in points
    ]
    rms = sqrt(fmean(value * value for value in residuals))
    return rms / max(atr_ref, EPSILON)


def _lookahead_bars(duration: int) -> int:
    return max(
        MAX_LOOKAHEAD_MIN_BARS,
        min(MAX_LOOKAHEAD_MAX_BARS, int(round(duration * 1.5))),
    )


def _invalidation_bars(duration: int) -> int:
    return max(
        POST_CONFIRM_INVALIDATION_MIN_BARS,
        min(POST_CONFIRM_INVALIDATION_MAX_BARS, int(round(duration * 0.75))),
    )


def _quality_score(values: Sequence[float], weights: Sequence[float]) -> float:
    score = sum(_clamp(value) * weight for value, weight in zip(values, weights, strict=True))
    return round(100 * score, 2)


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def _trend_quality(direction: str, strength: float, expected: str) -> float:
    if direction == "unknown":
        return 0.5
    if direction != expected:
        return 0.0
    return min(strength / 3.0, 1.0)


def _spacing_quality(value: int, minimum: int, maximum: int) -> float:
    if value < minimum or value > maximum:
        return 0.0
    preferred_low = minimum * 2
    preferred_high = max(preferred_low + 1, int(maximum * 0.65))
    if preferred_low <= value <= preferred_high:
        return 1.0
    if value < preferred_low:
        return (value - minimum) / max(preferred_low - minimum, 1)
    return (maximum - value) / max(maximum - preferred_high, 1)


def _touch_spacing_quality(pivots: Sequence[PivotPoint]) -> float:
    indices = sorted(item.candle_index for item in pivots)
    gaps = [right - left for left, right in zip(indices, indices[1:], strict=False)]
    if not gaps:
        return 0.0
    minimum = min(gaps)
    maximum = max(gaps)
    if maximum <= 0:
        return 0.0
    return min(minimum / maximum * 2.0, 1.0)


def _outline_segments(pivots: Sequence[PivotPoint]) -> list[dict[str, float | str]]:
    return [
        _segment(
            f"outline_{index}",
            left.pivot_time,
            float(left.price),
            right.pivot_time,
            float(right.price),
        )
        for index, (left, right) in enumerate(zip(pivots, pivots[1:], strict=False), start=1)
    ]


def _suppress_causal_duplicates(patterns: Sequence[PatternOccurrence]) -> list[PatternOccurrence]:
    """Suppress only later near-duplicates; never erase an earlier observation.

    This keeps the de-duplication causal. A later, prettier pattern cannot make a
    pattern that was already observable in the past disappear from history.
    """
    accepted: list[PatternOccurrence] = []
    for candidate in sorted(
        patterns,
        key=lambda item: (item.detected_at, item.pattern_type, item.pattern_key),
    ):
        duplicate = False
        candidate_times = {point["time"] for point in candidate.points}
        candidate_start = candidate.start_time.timestamp()
        candidate_end = candidate.detected_at.timestamp()
        candidate_span = max(candidate_end - candidate_start, 1.0)
        for previous in accepted:
            if previous.pattern_type != candidate.pattern_type:
                continue
            previous_times = {point["time"] for point in previous.points}
            common = len(candidate_times & previous_times)
            enough_common = common >= (4 if len(candidate.points) >= 6 else 2)

            overlap_start = max(candidate_start, previous.start_time.timestamp())
            overlap_end = min(candidate_end, previous.detected_at.timestamp())
            overlap = max(0.0, overlap_end - overlap_start)
            previous_span = max(
                previous.detected_at.timestamp() - previous.start_time.timestamp(),
                1.0,
            )
            overlap_ratio = overlap / min(candidate_span, previous_span)
            if enough_common or overlap_ratio >= OVERLAP_SUPPRESSION_RATIO:
                duplicate = True
                break
        if not duplicate:
            accepted.append(candidate)
    return accepted


def _occurrence(
    pivots: Sequence[PivotPoint],
    *,
    pattern_type: str,
    family: str,
    direction: PatternDirection,
    status: PatternStatus,
    breakout_level: Decimal | None,
    points: list[dict[str, float | str]],
    segments: list[dict[str, float | str]],
    transitions: list[PatternTransitionPoint],
    confirmed_at: datetime | None,
    failed_at: datetime | None,
    invalidated_at: datetime | None,
    metadata: dict[str, float | str | None],
) -> PatternOccurrence:
    detected_at = max(item.confirmed_at for item in pivots)
    end_time = max((item.occurred_at for item in transitions), default=detected_at)
    raw_key = f"{pattern_type}|" + "|".join(item.pivot_time.isoformat() for item in pivots)
    return PatternOccurrence(
        pattern_key=sha1(raw_key.encode(), usedforsecurity=False).hexdigest()[:24],
        pattern_type=pattern_type,
        family=family,
        direction=direction,
        status=status,
        start_time=pivots[0].pivot_time,
        detected_at=detected_at,
        end_time=end_time,
        confirmed_at=confirmed_at,
        failed_at=failed_at,
        invalidated_at=invalidated_at,
        breakout_level=breakout_level,
        candle_provenance=_provenance(pivots),
        points=points,
        segments=segments,
        metadata=metadata,
        transitions=transitions,
    )


def _transition(
    status: PatternStatus,
    occurred_at: datetime,
    provenance: str,
    payload: dict[str, float | str | None],
) -> PatternTransitionPoint:
    return PatternTransitionPoint(
        status=status,
        occurred_at=occurred_at,
        candle_provenance=provenance,
        payload=payload,
    )


def _point(pivot: PivotPoint) -> dict[str, float | str]:
    return {
        "kind": pivot.kind,
        "time": pivot.pivot_time.isoformat(),
        "confirmed_at": pivot.confirmed_at.isoformat(),
        "price": float(pivot.price),
    }


def _segment(
    name: str,
    time1: datetime,
    price1: float,
    time2: datetime,
    price2: float,
) -> dict[str, float | str]:
    return {
        "name": name,
        "time1": time1.isoformat(),
        "price1": price1,
        "time2": time2.isoformat(),
        "price2": price2,
    }


def _provenance(points: Iterable[PivotPoint]) -> str:
    if any(item.candle_provenance == "synthetic_proxy" for item in points):
        return "synthetic_proxy"
    return "native"
