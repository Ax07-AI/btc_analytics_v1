from datetime import UTC, datetime, timedelta

SUPPORTED_TIMEFRAMES: tuple[str, ...] = (
    "1s",
    "1m",
    "3m",
    "5m",
    "15m",
    "30m",
    "1h",
    "2h",
    "4h",
    "6h",
    "8h",
    "12h",
    "1d",
    "3d",
    "1w",
    "1M",
)

_FIXED_DELTAS: dict[str, timedelta] = {
    "1s": timedelta(seconds=1),
    "1m": timedelta(minutes=1),
    "3m": timedelta(minutes=3),
    "5m": timedelta(minutes=5),
    "15m": timedelta(minutes=15),
    "30m": timedelta(minutes=30),
    "1h": timedelta(hours=1),
    "2h": timedelta(hours=2),
    "4h": timedelta(hours=4),
    "6h": timedelta(hours=6),
    "8h": timedelta(hours=8),
    "12h": timedelta(hours=12),
    "1d": timedelta(days=1),
    "3d": timedelta(days=3),
    "1w": timedelta(weeks=1),
}


def validate_timeframe(timeframe: str) -> str:
    if timeframe not in SUPPORTED_TIMEFRAMES:
        supported = ", ".join(SUPPORTED_TIMEFRAMES)
        raise ValueError(f"Unsupported Binance timeframe {timeframe!r}. Supported: {supported}")
    return timeframe


def next_open_time(open_time: datetime, timeframe: str) -> datetime:
    validate_timeframe(timeframe)
    current = _ensure_utc(open_time)
    if timeframe != "1M":
        return current + _FIXED_DELTAS[timeframe]

    if current.month == 12:
        return current.replace(year=current.year + 1, month=1)
    return current.replace(month=current.month + 1)


def missing_slots_between(previous: datetime, current: datetime, timeframe: str) -> int:
    """Return how many expected candle opens are absent between two existing opens."""
    expected = next_open_time(previous, timeframe)
    current_utc = _ensure_utc(current)
    if current_utc <= expected:
        return 0

    if timeframe != "1M":
        delta = _FIXED_DELTAS[timeframe]
        return int((current_utc - expected) // delta)

    count = 0
    cursor = expected
    while cursor < current_utc:
        count += 1
        cursor = next_open_time(cursor, timeframe)
    return count


def milliseconds(value: datetime) -> int:
    utc_value = _ensure_utc(value)
    return int(utc_value.timestamp() * 1000)


def datetime_from_milliseconds(value: int) -> datetime:
    return datetime.fromtimestamp(value / 1000, tz=UTC)


def _ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        raise ValueError("datetime must be timezone-aware")
    return value.astimezone(UTC)
