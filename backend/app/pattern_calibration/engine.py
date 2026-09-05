from collections.abc import Sequence
from hashlib import sha1

from app.market_data.models import Candle
from app.pattern_calibration.domain import CandidateDiagnostic
from app.pattern_calibration.registry import PIVOT_SOURCE_P5, PIVOT_SOURCE_ZIGZAG
from app.patterns.domain import PatternOccurrence, PivotPoint
from app.patterns.engine import (
    EPSILON,
    _atr_reference,
    _atr_series,
    _classify_geometry,
    _detect_double,
    _detect_geometry,
    _detect_head_shoulders,
    _fit,
    _fit_error_atr,
    _prior_trend,
)
from app.patterns.registry import (
    DOUBLE_MAX_LEVEL_MISMATCH_ATR,
    DOUBLE_MAX_SPACING_BARS,
    DOUBLE_MIN_DEPTH_ATR,
    DOUBLE_MIN_SPACING_BARS,
    GEOMETRY_MAX_APEX_MULTIPLE,
    GEOMETRY_MAX_DURATION_BARS,
    GEOMETRY_MAX_LINE_ERROR_ATR,
    GEOMETRY_MIN_DURATION_BARS,
    GEOMETRY_MIN_WIDTH_ATR,
    HS_MAX_NECKLINE_MISMATCH_ATR,
    HS_MAX_SHOULDER_MISMATCH_ATR,
    HS_MAX_TIME_SYMMETRY,
    HS_MIN_HEAD_PROMINENCE_ATR,
    HS_MIN_TIME_SYMMETRY,
    PIVOT_ATR_PERIOD,
)


def calibrate_pattern_candidates(
    candles: Sequence[Candle],
    *,
    p5_pivots: Sequence[PivotPoint],
    zigzag_pivots: Sequence[PivotPoint],
) -> list[CandidateDiagnostic]:
    """Evaluate P5.v2 rules against both canonical pivot sources.

    This function is diagnostic only. It never changes the production P5 pattern
    registry and it never promotes a rejected candidate into a chart pattern.
    """
    if not candles:
        return []
    atr = _atr_series(candles, PIVOT_ATR_PERIOD)
    diagnostics: list[CandidateDiagnostic] = []
    diagnostics.extend(
        _source_diagnostics(candles, atr, _alternating(p5_pivots), PIVOT_SOURCE_P5)
    )
    diagnostics.extend(
        _source_diagnostics(
            candles,
            atr,
            _alternating(zigzag_pivots),
            PIVOT_SOURCE_ZIGZAG,
        )
    )
    return diagnostics


def _source_diagnostics(
    candles: Sequence[Candle],
    atr: Sequence[float],
    pivots: Sequence[PivotPoint],
    pivot_source: str,
) -> list[CandidateDiagnostic]:
    rows: list[CandidateDiagnostic] = []
    for index in range(len(pivots)):
        if index >= 2:
            window = pivots[index - 2 : index + 1]
            kinds = tuple(item.kind for item in window)
            if kinds in {("high", "low", "high"), ("low", "high", "low")}:
                occurrence = _detect_double(candles, atr, window)
                reasons, metrics, pattern_type = _diagnose_double(candles, atr, window)
                rows.append(
                    _candidate(
                        pivot_source,
                        "double",
                        pattern_type,
                        window,
                        occurrence,
                        reasons,
                        metrics,
                    )
                )
        if index >= 4:
            window = pivots[index - 4 : index + 1]
            kinds = tuple(item.kind for item in window)
            if kinds in {
                ("high", "low", "high", "low", "high"),
                ("low", "high", "low", "high", "low"),
            }:
                occurrence = _detect_head_shoulders(candles, atr, window)
                reasons, metrics, pattern_type = _diagnose_head_shoulders(
                    candles,
                    atr,
                    window,
                )
                rows.append(
                    _candidate(
                        pivot_source,
                        "head_shoulders",
                        pattern_type,
                        window,
                        occurrence,
                        reasons,
                        metrics,
                    )
                )
        if index >= 5:
            window = pivots[index - 5 : index + 1]
            if sum(item.kind == "high" for item in window) == 3 and sum(
                item.kind == "low" for item in window
            ) == 3:
                occurrence = _detect_geometry(candles, atr, window)
                reasons, metrics, pattern_type = _diagnose_geometry(atr, window)
                rows.append(
                    _candidate(
                        pivot_source,
                        "geometry",
                        pattern_type,
                        window,
                        occurrence,
                        reasons,
                        metrics,
                    )
                )
    return rows


def _candidate(
    pivot_source: str,
    candidate_family: str,
    diagnosed_pattern_type: str,
    pivots: Sequence[PivotPoint],
    occurrence: PatternOccurrence | None,
    reasons: list[str],
    metrics: dict[str, float | str | None],
) -> CandidateDiagnostic:
    accepted = occurrence is not None
    pattern_type = occurrence.pattern_type if occurrence is not None else diagnosed_pattern_type
    normalized_reasons = [] if accepted else (reasons or ["not_accepted_by_p5_v2"])
    raw_key = "|".join(
        [
            pivot_source,
            candidate_family,
            pattern_type,
            *(item.pivot_time.isoformat() for item in pivots),
        ]
    )
    detected_at = max(item.confirmed_at for item in pivots)
    diagnostic_flags: list[str] = []
    if occurrence is not None:
        transition_times = [
            value
            for value in (
                occurrence.confirmed_at,
                occurrence.failed_at,
                occurrence.invalidated_at,
            )
            if value is not None
        ]
        if any(value < detected_at for value in transition_times):
            diagnostic_flags.append("lifecycle_transition_before_candidate_detection")
    return CandidateDiagnostic(
        candidate_key=sha1(raw_key.encode("utf-8")).hexdigest()[:24],
        pivot_source=pivot_source,
        candidate_family=candidate_family,
        pattern_type=pattern_type,
        accepted=accepted,
        pattern_key=occurrence.pattern_key if occurrence is not None else None,
        status=occurrence.status if occurrence is not None else "rejected",
        start_time=min(item.pivot_time for item in pivots),
        end_time=max(item.pivot_time for item in pivots),
        detected_at=detected_at,
        rejection_reasons=normalized_reasons,
        diagnostic_flags=diagnostic_flags,
        metrics=metrics,
        points=[
            {
                "kind": item.kind,
                "time": item.pivot_time.isoformat(),
                "confirmed_at": item.confirmed_at.isoformat(),
                "price": float(item.price),
            }
            for item in pivots
        ],
    )


def _diagnose_double(
    candles: Sequence[Candle],
    atr: Sequence[float],
    pivots: Sequence[PivotPoint],
) -> tuple[list[str], dict[str, float | str | None], str]:
    bearish = pivots[0].kind == "high"
    pattern_type = "double_top" if bearish else "double_bottom"
    expected_trend = "up" if bearish else "down"
    spacing = pivots[2].candle_index - pivots[0].candle_index
    atr_ref = _atr_reference(atr, [item.candle_index for item in pivots])
    outer_mean = (float(pivots[0].price) + float(pivots[2].price)) / 2
    mismatch_atr = abs(float(pivots[0].price) - float(pivots[2].price)) / atr_ref
    neckline = float(pivots[1].price)
    depth = (outer_mean - neckline) if bearish else (neckline - outer_mean)
    depth_atr = depth / atr_ref
    trend_direction, trend_strength_atr, trend_slope_atr = _prior_trend(
        candles,
        atr,
        pivots[0].candle_index,
    )
    reasons: list[str] = []
    if spacing < DOUBLE_MIN_SPACING_BARS:
        reasons.append("spacing_too_short")
    if spacing > DOUBLE_MAX_SPACING_BARS:
        reasons.append("spacing_too_long")
    if mismatch_atr > DOUBLE_MAX_LEVEL_MISMATCH_ATR:
        reasons.append("outer_levels_too_far_apart")
    if depth_atr < DOUBLE_MIN_DEPTH_ATR:
        reasons.append("intermediate_retracement_too_shallow")
    if trend_direction not in {expected_trend, "unknown"}:
        reasons.append("prior_trend_conflict")
    return (
        reasons,
        {
            "spacing_bars": float(spacing),
            "level_mismatch_atr": mismatch_atr,
            "depth_atr": depth_atr,
            "prior_trend": trend_direction,
            "prior_trend_strength_atr": trend_strength_atr,
            "prior_trend_slope_atr_per_bar": trend_slope_atr,
        },
        pattern_type,
    )


def _diagnose_head_shoulders(
    candles: Sequence[Candle],
    atr: Sequence[float],
    pivots: Sequence[PivotPoint],
) -> tuple[list[str], dict[str, float | str | None], str]:
    bearish = pivots[0].kind == "high"
    pattern_type = "head_shoulders" if bearish else "inverse_head_shoulders"
    expected_trend = "up" if bearish else "down"
    atr_ref = _atr_reference(atr, [item.candle_index for item in pivots])
    left = float(pivots[0].price)
    head = float(pivots[2].price)
    right = float(pivots[4].price)
    shoulder_mismatch_atr = abs(left - right) / atr_ref
    neckline_mismatch_atr = abs(float(pivots[1].price) - float(pivots[3].price)) / atr_ref
    shoulder_reference = max(left, right) if bearish else min(left, right)
    head_prominence = (head - shoulder_reference) if bearish else (shoulder_reference - head)
    head_prominence_atr = head_prominence / atr_ref
    left_duration = pivots[2].candle_index - pivots[0].candle_index
    right_duration = pivots[4].candle_index - pivots[2].candle_index
    time_symmetry = (
        left_duration / right_duration if left_duration > 0 and right_duration > 0 else 0.0
    )
    trend_direction, trend_strength_atr, trend_slope_atr = _prior_trend(
        candles,
        atr,
        pivots[0].candle_index,
    )
    reasons: list[str] = []
    if shoulder_mismatch_atr > HS_MAX_SHOULDER_MISMATCH_ATR:
        reasons.append("shoulders_too_asymmetric")
    if neckline_mismatch_atr > HS_MAX_NECKLINE_MISMATCH_ATR:
        reasons.append("neckline_points_too_asymmetric")
    if head_prominence_atr < HS_MIN_HEAD_PROMINENCE_ATR:
        reasons.append("head_not_prominent_enough")
    if left_duration <= 0 or right_duration <= 0:
        reasons.append("invalid_time_order")
    elif time_symmetry < HS_MIN_TIME_SYMMETRY or time_symmetry > HS_MAX_TIME_SYMMETRY:
        reasons.append("time_symmetry_out_of_range")
    if trend_direction not in {expected_trend, "unknown"}:
        reasons.append("prior_trend_conflict")
    return (
        reasons,
        {
            "shoulder_mismatch_atr": shoulder_mismatch_atr,
            "neckline_mismatch_atr": neckline_mismatch_atr,
            "head_prominence_atr": head_prominence_atr,
            "time_symmetry_ratio": time_symmetry,
            "prior_trend": trend_direction,
            "prior_trend_strength_atr": trend_strength_atr,
            "prior_trend_slope_atr_per_bar": trend_slope_atr,
        },
        pattern_type,
    )


def _diagnose_geometry(
    atr: Sequence[float],
    pivots: Sequence[PivotPoint],
) -> tuple[list[str], dict[str, float | str | None], str]:
    highs = [item for item in pivots if item.kind == "high"]
    lows = [item for item in pivots if item.kind == "low"]
    start_index = min(item.candle_index for item in pivots)
    end_index = max(item.candle_index for item in pivots)
    duration = end_index - start_index
    atr_ref = _atr_reference(atr, [item.candle_index for item in pivots])
    high_slope, high_intercept = _fit(highs)
    low_slope, low_intercept = _fit(lows)
    high_error_atr = _fit_error_atr(highs, high_slope, high_intercept, atr_ref)
    low_error_atr = _fit_error_atr(lows, low_slope, low_intercept, atr_ref)
    upper_start = high_slope * start_index + high_intercept
    lower_start = low_slope * start_index + low_intercept
    upper_end = high_slope * end_index + high_intercept
    lower_end = low_slope * end_index + low_intercept
    width_start = upper_start - lower_start
    width_end = upper_end - lower_end
    width_ratio = width_end / width_start if width_start > EPSILON else 0.0
    high_slope_atr = high_slope / atr_ref
    low_slope_atr = low_slope / atr_ref
    classification = _classify_geometry(high_slope_atr, low_slope_atr, width_ratio)
    pattern_type = classification[0] if classification is not None else "geometry_unclassified"
    converging = classification[2] if classification is not None else False
    apex_index: float | None = None
    reasons: list[str] = []
    if duration < GEOMETRY_MIN_DURATION_BARS:
        reasons.append("duration_too_short")
    if duration > GEOMETRY_MAX_DURATION_BARS:
        reasons.append("duration_too_long")
    if max(high_error_atr, low_error_atr) > GEOMETRY_MAX_LINE_ERROR_ATR:
        reasons.append("trendline_fit_error_too_high")
    if width_start <= 0 or width_end <= 0:
        reasons.append("trendline_bounds_crossed")
    elif min(width_start, width_end) / atr_ref < GEOMETRY_MIN_WIDTH_ATR:
        reasons.append("structure_too_narrow")
    if classification is None:
        reasons.append("geometry_not_classified")
    elif converging:
        slope_delta = high_slope - low_slope
        if abs(slope_delta) <= EPSILON:
            reasons.append("parallel_lines_have_no_apex")
        else:
            apex_index = (low_intercept - high_intercept) / slope_delta
            if apex_index <= end_index + 1:
                reasons.append("apex_not_in_future")
            elif apex_index > end_index + duration * GEOMETRY_MAX_APEX_MULTIPLE:
                reasons.append("apex_too_far")
    return (
        reasons,
        {
            "duration_bars": float(duration),
            "high_slope_atr_per_bar": high_slope_atr,
            "low_slope_atr_per_bar": low_slope_atr,
            "high_line_error_atr": high_error_atr,
            "low_line_error_atr": low_error_atr,
            "width_start_atr": width_start / atr_ref,
            "width_end_atr": width_end / atr_ref,
            "width_ratio": width_ratio,
            "apex_index": apex_index,
        },
        pattern_type,
    )


def _alternating(pivots: Sequence[PivotPoint]) -> list[PivotPoint]:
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
