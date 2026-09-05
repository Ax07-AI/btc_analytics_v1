from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from app.indicators.engine import ATRState
from app.market_data.models import Candle
from app.zigzag.domain import ZigZagKind, ZigZagSwingPoint


@dataclass(slots=True)
class _Candidate:
    kind: ZigZagKind
    index: int
    price: float
    atr: float
    provenance: str


def detect_zigzag_swings(
    candles: list[Candle],
    *,
    atr_period: int,
    reversal_atr: float,
) -> list[ZigZagSwingPoint]:
    """Return confirmed causal ZigZag swings from closed candles only.

    The geometric point is placed at ``pivot_time`` but it only becomes observable at
    ``confirmed_at``. The reversal threshold is locked to ATR at the candidate pivot,
    so later volatility cannot move the confirmation requirement retroactively.
    """
    if atr_period < 1:
        raise ValueError("atr_period must be >= 1")
    if reversal_atr <= 0:
        raise ValueError("reversal_atr must be > 0")
    if not candles:
        return []

    atr_state = ATRState(atr_period)
    atr_values: list[float | None] = []
    for candle in candles:
        atr_values.append(
            atr_state.push(float(candle.high), float(candle.low), float(candle.close))
        )

    first_ready = next((index for index, value in enumerate(atr_values) if value is not None), None)
    if first_ready is None:
        return []

    first_atr = atr_values[first_ready]
    assert first_atr is not None
    high_candidate = _Candidate(
        kind="high",
        index=first_ready,
        price=float(candles[first_ready].high),
        atr=first_atr,
        provenance=candles[first_ready].provenance,
    )
    low_candidate = _Candidate(
        kind="low",
        index=first_ready,
        price=float(candles[first_ready].low),
        atr=first_atr,
        provenance=candles[first_ready].provenance,
    )

    direction: Literal["seeking_high", "seeking_low"] | None = None
    candidate: _Candidate | None = None
    swings: list[ZigZagSwingPoint] = []

    for index in range(first_ready + 1, len(candles)):
        candle = candles[index]
        atr = atr_values[index]
        if atr is None:
            continue
        high = float(candle.high)
        low = float(candle.low)

        if direction is None:
            previous_high = high_candidate
            previous_low = low_candidate
            high_updated = high > previous_high.price
            low_updated = low < previous_low.price
            if high_updated:
                high_candidate = _Candidate("high", index, high, atr, candle.provenance)
            if low_updated:
                low_candidate = _Candidate("low", index, low, atr, candle.provenance)

            rise_triggered = high >= low_candidate.price + reversal_atr * low_candidate.atr
            fall_triggered = low <= high_candidate.price - reversal_atr * high_candidate.atr

            # If both directions are possible on the same OHLC candle, intrabar order
            # is unknowable. Keep observing instead of inventing the first swing.
            if rise_triggered and fall_triggered:
                continue
            if rise_triggered and not low_updated:
                swings.append(
                    _confirmed_swing(
                        low_candidate,
                        candles,
                        confirmed_index=index,
                        confirmation_provenance=candle.provenance,
                        previous=None,
                        reversal_atr=reversal_atr,
                    )
                )
                direction = "seeking_high"
                candidate = _Candidate("high", index, high, atr, candle.provenance)
            elif fall_triggered and not high_updated:
                swings.append(
                    _confirmed_swing(
                        high_candidate,
                        candles,
                        confirmed_index=index,
                        confirmation_provenance=candle.provenance,
                        previous=None,
                        reversal_atr=reversal_atr,
                    )
                )
                direction = "seeking_low"
                candidate = _Candidate("low", index, low, atr, candle.provenance)
            continue

        assert candidate is not None
        if direction == "seeking_high":
            if high > candidate.price:
                candidate = _Candidate("high", index, high, atr, candle.provenance)
                # A newly-created extreme cannot also be safely confirmed on the same
                # OHLC candle because high/low ordering is unknown.
                continue
            if low <= candidate.price - reversal_atr * candidate.atr:
                previous = swings[-1] if swings else None
                swings.append(
                    _confirmed_swing(
                        candidate,
                        candles,
                        confirmed_index=index,
                        confirmation_provenance=candle.provenance,
                        previous=previous,
                        reversal_atr=reversal_atr,
                    )
                )
                direction = "seeking_low"
                candidate = _Candidate("low", index, low, atr, candle.provenance)
        else:
            if low < candidate.price:
                candidate = _Candidate("low", index, low, atr, candle.provenance)
                continue
            if high >= candidate.price + reversal_atr * candidate.atr:
                previous = swings[-1] if swings else None
                swings.append(
                    _confirmed_swing(
                        candidate,
                        candles,
                        confirmed_index=index,
                        confirmation_provenance=candle.provenance,
                        previous=previous,
                        reversal_atr=reversal_atr,
                    )
                )
                direction = "seeking_high"
                candidate = _Candidate("high", index, high, atr, candle.provenance)

    return swings


def _confirmed_swing(
    candidate: _Candidate,
    candles: list[Candle],
    *,
    confirmed_index: int,
    confirmation_provenance: str,
    previous: ZigZagSwingPoint | None,
    reversal_atr: float,
) -> ZigZagSwingPoint:
    amplitude_pct: float | None = None
    amplitude_atr: float | None = None
    bars_from_previous: int | None = None
    if previous is not None:
        previous_price = float(previous.price)
        delta = candidate.price - previous_price
        amplitude_pct = 100.0 * delta / previous_price if previous_price else None
        amplitude_atr = delta / previous.atr_at_pivot if previous.atr_at_pivot else None
        bars_from_previous = candidate.index - previous.candle_index

    return ZigZagSwingPoint(
        kind=candidate.kind,
        pivot_time=candles[candidate.index].open_time,
        confirmed_at=candles[confirmed_index].open_time,
        price=Decimal(str(candidate.price)),
        atr_at_pivot=candidate.atr,
        reversal_threshold=reversal_atr * candidate.atr,
        amplitude_pct=amplitude_pct,
        amplitude_atr=amplitude_atr,
        bars_from_previous=bars_from_previous,
        candle_provenance=candidate.provenance,
        confirmation_candle_provenance=confirmation_provenance,
        candle_index=candidate.index,
        confirmed_index=confirmed_index,
    )
