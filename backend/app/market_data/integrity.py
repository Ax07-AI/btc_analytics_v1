from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime

from app.market_data.domain import Gap, GapKind
from app.market_data.timeframes import next_open_time, validate_timeframe


@dataclass(frozen=True, slots=True)
class ProviderUnavailableWindow:
    source: str
    symbol: str
    start: datetime
    end: datetime
    reason: str


# Binance removed BTC/USDC spot trading at 2022-09-29 03:00 UTC and
# reopened BTC/USDC at 2023-03-12 06:30 UTC. A candle is classified as
# structural only when its complete interval lies inside this unavailable window.
PROVIDER_UNAVAILABLE_WINDOWS: tuple[ProviderUnavailableWindow, ...] = (
    ProviderUnavailableWindow(
        source="binance_spot",
        symbol="BTCUSDC",
        start=datetime(2022, 9, 29, 3, 0, tzinfo=UTC),
        end=datetime(2023, 3, 12, 6, 30, tzinfo=UTC),
        reason="BTCUSDC spot pair unavailable on Binance between delisting and relisting",
    ),
)


def find_gaps(open_times: Iterable[datetime], timeframe: str) -> list[Gap]:
    validate_timeframe(timeframe)
    gaps: list[Gap] = []
    previous: datetime | None = None

    for current in open_times:
        if previous is None:
            previous = current
            continue

        first_missing = next_open_time(previous, timeframe)
        if first_missing >= current:
            previous = current
            continue

        last_missing = first_missing
        missing = 1
        candidate = next_open_time(last_missing, timeframe)
        while candidate < current:
            last_missing = candidate
            missing += 1
            candidate = next_open_time(candidate, timeframe)

        gaps.append(
            Gap(
                timeframe=timeframe,
                after_open_time=previous,
                before_open_time=current,
                first_missing_open_time=first_missing,
                last_missing_open_time=last_missing,
                missing_candles=missing,
            )
        )
        previous = current

    return gaps


def classify_gaps(
    gaps: Iterable[Gap],
    *,
    source: str,
    symbol: str,
) -> list[Gap]:
    classified: list[Gap] = []
    for gap in gaps:
        classified.extend(_classify_gap(gap, source=source, symbol=symbol))
    return classified


def total_missing_candles(gaps: Iterable[Gap], *, kind: GapKind | None = None) -> int:
    return sum(gap.missing_candles for gap in gaps if kind is None or gap.kind == kind)


def _classify_gap(gap: Gap, *, source: str, symbol: str) -> list[Gap]:
    segments: list[Gap] = []
    segment_kind: GapKind | None = None
    segment_reason: str | None = None
    segment_first: datetime | None = None
    segment_last: datetime | None = None
    segment_count = 0

    current = gap.first_missing_open_time
    while current <= gap.last_missing_open_time:
        current_kind, current_reason = _classify_slot(
            current,
            timeframe=gap.timeframe,
            source=source,
            symbol=symbol,
        )
        if segment_kind is None:
            segment_kind = current_kind
            segment_reason = current_reason
            segment_first = current
        elif current_kind != segment_kind or current_reason != segment_reason:
            assert segment_first is not None
            assert segment_last is not None
            segments.append(
                _segment(
                    gap,
                    first=segment_first,
                    last=segment_last,
                    count=segment_count,
                    kind=segment_kind,
                    reason=segment_reason,
                )
            )
            segment_kind = current_kind
            segment_reason = current_reason
            segment_first = current
            segment_count = 0

        segment_last = current
        segment_count += 1
        current = next_open_time(current, gap.timeframe)

    if segment_kind is not None and segment_first is not None and segment_last is not None:
        segments.append(
            _segment(
                gap,
                first=segment_first,
                last=segment_last,
                count=segment_count,
                kind=segment_kind,
                reason=segment_reason,
            )
        )
    return segments


def _classify_slot(
    open_time: datetime,
    *,
    timeframe: str,
    source: str,
    symbol: str,
) -> tuple[GapKind, str | None]:
    slot_end = next_open_time(open_time, timeframe)
    for window in PROVIDER_UNAVAILABLE_WINDOWS:
        if window.source != source or window.symbol != symbol:
            continue
        if open_time >= window.start and slot_end <= window.end:
            return "structural", window.reason
    return "unexpected", None


def _segment(
    parent: Gap,
    *,
    first: datetime,
    last: datetime,
    count: int,
    kind: GapKind,
    reason: str | None,
) -> Gap:
    return Gap(
        timeframe=parent.timeframe,
        after_open_time=parent.after_open_time,
        before_open_time=parent.before_open_time,
        first_missing_open_time=first,
        last_missing_open_time=last,
        missing_candles=count,
        kind=kind,
        reason=reason,
    )
