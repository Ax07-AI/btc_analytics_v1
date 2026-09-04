from collections.abc import Iterator

from app.events.domain import EventOccurrence
from app.events.registry import EVENT_BY_TYPE
from app.indicators.domain import IndicatorPoint
from app.market_data.models import Candle


def detect_events(
    candle: Candle,
    point: IndicatorPoint,
    previous_candle: Candle | None,
    previous_point: IndicatorPoint | None,
) -> Iterator[EventOccurrence]:
    if previous_point is None:
        return

    current = point.values
    previous = previous_point.values

    yield from _cross_event(
        point, previous, current, "ema_9", "ema_20", "ema_9_cross_20_up", "ema_9_cross_20_down"
    )
    yield from _cross_event(
        point, previous, current, "ema_20", "ema_50", "ema_20_cross_50_up", "ema_20_cross_50_down"
    )
    yield from _cross_event(
        point,
        previous,
        current,
        "ema_50",
        "ema_200",
        "ema_50_cross_200_up",
        "ema_50_cross_200_down",
    )

    if previous_candle is not None:
        previous_close = float(previous_candle.close)
        current_close = float(candle.close)
        yield from _cross_scalar_series(
            point,
            previous_close,
            current_close,
            previous.get("ema_200"),
            current.get("ema_200"),
            "price_cross_ema_200_up",
            "price_cross_ema_200_down",
            payload_key="ema_200",
        )

    yield from _threshold_pair(
        point, previous, current, "rsi_14", 30.0, "rsi_exit_oversold", "rsi_enter_oversold"
    )
    yield from _threshold_pair(
        point, previous, current, "rsi_14", 50.0, "rsi_cross_50_up", "rsi_cross_50_down"
    )
    yield from _threshold_pair(
        point, previous, current, "rsi_14", 70.0, "rsi_enter_overbought", "rsi_exit_overbought"
    )

    yield from _cross_event(
        point,
        previous,
        current,
        "macd_12_26_9",
        "macd_signal_12_26_9",
        "macd_cross_up",
        "macd_cross_down",
    )
    yield from _threshold_pair(
        point,
        previous,
        current,
        "macd_hist_12_26_9",
        0.0,
        "macd_hist_zero_up",
        "macd_hist_zero_down",
    )
    yield from _threshold_pair(
        point, previous, current, "roc_12", 0.0, "roc_zero_up", "roc_zero_down"
    )
    yield from _threshold_pair(
        point, previous, current, "adx_14", 25.0, "adx_cross_25_up", "adx_cross_25_down"
    )
    yield from _cross_event(
        point, previous, current, "plus_di_14", "minus_di_14", "dmi_cross_up", "dmi_cross_down"
    )

    yield from _band_break(
        point,
        previous_candle,
        candle,
        previous,
        current,
        band_key="bb_upper_20_2",
        event_type="bollinger_upper_break",
        upward=True,
    )
    yield from _band_break(
        point,
        previous_candle,
        candle,
        previous,
        current,
        band_key="bb_lower_20_2",
        event_type="bollinger_lower_break",
        upward=False,
    )

    donchian_upper = current.get("donchian_upper_20")
    if donchian_upper is not None and float(candle.high) > donchian_upper:
        yield _occurrence(
            point,
            "donchian_high_break",
            {"high": float(candle.high), "donchian_upper_20": donchian_upper},
        )
    donchian_lower = current.get("donchian_lower_20")
    if donchian_lower is not None and float(candle.low) < donchian_lower:
        yield _occurrence(
            point,
            "donchian_low_break",
            {"low": float(candle.low), "donchian_lower_20": donchian_lower},
        )

    previous_volume_ratio = previous.get("volume_ratio_20")
    current_volume_ratio = current.get("volume_ratio_20")
    if (
        previous_volume_ratio is not None
        and current_volume_ratio is not None
        and previous_volume_ratio < 1.5 <= current_volume_ratio
    ):
        yield _occurrence(point, "volume_spike_20", {"volume_ratio_20": current_volume_ratio})

    yield from _threshold_pair(
        point, previous, current, "mfi_14", 20.0, "mfi_exit_oversold", "mfi_enter_oversold"
    )
    yield from _threshold_pair(
        point, previous, current, "mfi_14", 80.0, "mfi_enter_overbought", "mfi_exit_overbought"
    )


def _cross_event(
    point: IndicatorPoint,
    previous: dict[str, float | None],
    current: dict[str, float | None],
    left_key: str,
    right_key: str,
    up_event: str,
    down_event: str,
) -> Iterator[EventOccurrence]:
    previous_left = previous.get(left_key)
    previous_right = previous.get(right_key)
    current_left = current.get(left_key)
    current_right = current.get(right_key)
    if None in (previous_left, previous_right, current_left, current_right):
        return
    assert previous_left is not None
    assert previous_right is not None
    assert current_left is not None
    assert current_right is not None
    if previous_left <= previous_right and current_left > current_right:
        yield _occurrence(point, up_event, {left_key: current_left, right_key: current_right})
    elif previous_left >= previous_right and current_left < current_right:
        yield _occurrence(point, down_event, {left_key: current_left, right_key: current_right})


def _cross_scalar_series(
    point: IndicatorPoint,
    previous_scalar: float,
    current_scalar: float,
    previous_series: float | None,
    current_series: float | None,
    up_event: str,
    down_event: str,
    *,
    payload_key: str,
) -> Iterator[EventOccurrence]:
    if previous_series is None or current_series is None:
        return
    if previous_scalar <= previous_series and current_scalar > current_series:
        yield _occurrence(point, up_event, {"close": current_scalar, payload_key: current_series})
    elif previous_scalar >= previous_series and current_scalar < current_series:
        yield _occurrence(point, down_event, {"close": current_scalar, payload_key: current_series})


def _threshold_pair(
    point: IndicatorPoint,
    previous: dict[str, float | None],
    current: dict[str, float | None],
    key: str,
    threshold: float,
    up_event: str,
    down_event: str,
) -> Iterator[EventOccurrence]:
    previous_value = previous.get(key)
    current_value = current.get(key)
    if previous_value is None or current_value is None:
        return
    if previous_value < threshold <= current_value:
        yield _occurrence(point, up_event, {key: current_value, "threshold": threshold})
    elif previous_value > threshold >= current_value:
        yield _occurrence(point, down_event, {key: current_value, "threshold": threshold})


def _band_break(
    point: IndicatorPoint,
    previous_candle: Candle | None,
    candle: Candle,
    previous: dict[str, float | None],
    current: dict[str, float | None],
    *,
    band_key: str,
    event_type: str,
    upward: bool,
) -> Iterator[EventOccurrence]:
    if previous_candle is None:
        return
    previous_band = previous.get(band_key)
    current_band = current.get(band_key)
    if previous_band is None or current_band is None:
        return
    previous_close = float(previous_candle.close)
    current_close = float(candle.close)
    crossed = (
        previous_close <= previous_band and current_close > current_band
        if upward
        else previous_close >= previous_band and current_close < current_band
    )
    if crossed:
        yield _occurrence(point, event_type, {"close": current_close, band_key: current_band})


def _occurrence(
    point: IndicatorPoint,
    event_type: str,
    payload: dict[str, float | str | None],
) -> EventOccurrence:
    definition = EVENT_BY_TYPE[event_type]
    return EventOccurrence(
        source=point.source,
        symbol=point.symbol,
        timeframe=point.timeframe,
        open_time=point.open_time,
        event_type=event_type,
        family=definition.family,
        direction=definition.direction,
        candle_provenance=point.candle_provenance,
        payload=payload,
    )
