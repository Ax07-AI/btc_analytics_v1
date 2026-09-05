from collections.abc import Sequence
from datetime import UTC, datetime
from statistics import mean, median

from app.forward_analysis.domain import (
    AnchorOutcome,
    FirstHit,
    HorizonOutcome,
    HorizonStatistics,
    IncompleteReason,
)
from app.market_data.models import Candle
from app.market_data.timeframes import next_open_time

FORWARD_ENGINE_VERSION = "p6.v1"


def compute_anchor_outcomes(
    *,
    occurrence_key: str,
    anchor: Candle,
    future: Sequence[Candle],
    horizons: Sequence[int],
    first_hit_up_pct: float | None,
    first_hit_down_pct: float | None,
) -> AnchorOutcome:
    reference = float(anchor.close)
    results: list[HorizonOutcome] = []
    for horizon in horizons:
        available = min(len(future), horizon)
        candidate = list(future[:available])
        reason: IncompleteReason | None = None
        if available < horizon:
            reason = "end_of_series"
        elif not _contiguous(anchor, candidate):
            reason = "data_gap"

        if reason is not None:
            results.append(
                HorizonOutcome(
                    horizon=horizon,
                    complete=False,
                    available_bars=available,
                    incomplete_reason=reason,
                    forward_return_pct=None,
                    max_upside_pct=None,
                    max_downside_pct=None,
                    time_to_max_upside_bars=None,
                    time_to_max_downside_bars=None,
                    first_hit=None,
                    first_hit_bars=None,
                    future_contains_synthetic=any(
                        row.provenance != "native" for row in candidate
                    ),
                )
            )
            continue

        highs = [float(row.high) for row in candidate]
        lows = [float(row.low) for row in candidate]
        final_close = float(candidate[-1].close)
        max_high = max(highs)
        min_low = min(lows)
        hit, hit_bars = _first_hit(
            candidate,
            reference=reference,
            up_pct=first_hit_up_pct,
            down_pct=first_hit_down_pct,
        )
        results.append(
            HorizonOutcome(
                horizon=horizon,
                complete=True,
                available_bars=horizon,
                incomplete_reason=None,
                forward_return_pct=(final_close / reference - 1.0) * 100.0,
                max_upside_pct=(max_high / reference - 1.0) * 100.0,
                max_downside_pct=(min_low / reference - 1.0) * 100.0,
                time_to_max_upside_bars=highs.index(max_high) + 1,
                time_to_max_downside_bars=lows.index(min_low) + 1,
                first_hit=hit,
                first_hit_bars=hit_bars,
                future_contains_synthetic=any(row.provenance != "native" for row in candidate),
            )
        )
    return AnchorOutcome(
        occurrence_key=occurrence_key,
        anchor_time=anchor.open_time,
        reference_close=reference,
        candle_provenance=anchor.provenance,
        outcomes=tuple(results),
    )


def aggregate_outcomes(
    outcomes: Sequence[AnchorOutcome], horizons: Sequence[int]
) -> list[HorizonStatistics]:
    result: list[HorizonStatistics] = []
    for horizon in horizons:
        rows = [
            item
            for outcome in outcomes
            for item in outcome.outcomes
            if item.horizon == horizon
        ]
        complete = [item for item in rows if item.complete]
        returns = [
            item.forward_return_pct
            for item in complete
            if item.forward_return_pct is not None
        ]
        upsides = [item.max_upside_pct for item in complete if item.max_upside_pct is not None]
        downsides = [
            item.max_downside_pct
            for item in complete
            if item.max_downside_pct is not None
        ]
        first_hit_counts: dict[str, int] = {}
        for item in complete:
            if item.first_hit is None:
                continue
            first_hit_counts[item.first_hit] = first_hit_counts.get(item.first_hit, 0) + 1
        result.append(
            HorizonStatistics(
                horizon=horizon,
                total_occurrences=len(rows),
                complete_occurrences=len(complete),
                incomplete_occurrences=len(rows) - len(complete),
                positive_returns=sum(value > 0 for value in returns),
                zero_returns=sum(value == 0 for value in returns),
                negative_returns=sum(value < 0 for value in returns),
                mean_return_pct=_mean(returns),
                median_return_pct=_median(returns),
                min_return_pct=min(returns) if returns else None,
                max_return_pct=max(returns) if returns else None,
                p25_return_pct=_quantile(returns, 0.25),
                p75_return_pct=_quantile(returns, 0.75),
                mean_max_upside_pct=_mean(upsides),
                median_max_upside_pct=_median(upsides),
                mean_max_downside_pct=_mean(downsides),
                median_max_downside_pct=_median(downsides),
                first_hit_counts=first_hit_counts,
            )
        )
    return result


def _first_hit(
    candles: Sequence[Candle],
    *,
    reference: float,
    up_pct: float | None,
    down_pct: float | None,
) -> tuple[FirstHit | None, int | None]:
    if up_pct is None or down_pct is None:
        return None, None
    up_level = reference * (1.0 + up_pct / 100.0)
    down_level = reference * (1.0 - down_pct / 100.0)
    for index, candle in enumerate(candles, start=1):
        up = float(candle.high) >= up_level
        down = float(candle.low) <= down_level
        if up and down:
            return "ambiguous_same_candle", index
        if up:
            return "up", index
        if down:
            return "down", index
    return "none", None


def _contiguous(anchor: Candle, future: Sequence[Candle]) -> bool:
    previous = _utc_datetime(anchor.open_time)
    for candle in future:
        if _utc_key(candle.open_time) != _utc_key(next_open_time(previous, anchor.timeframe)):
            return False
        previous = _utc_datetime(candle.open_time)
    return True


def _utc_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _utc_key(value: datetime) -> datetime:
    return _utc_datetime(value)


def _mean(values: Sequence[float]) -> float | None:
    return mean(values) if values else None


def _median(values: Sequence[float]) -> float | None:
    return median(values) if values else None


def _quantile(values: Sequence[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * q
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction
