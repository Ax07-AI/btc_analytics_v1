from datetime import UTC, datetime

from app.market_data.integrity import find_gaps, total_missing_candles


def test_find_gaps_reports_missing_candles() -> None:
    opens = [
        datetime(2026, 9, 4, 10, 0, tzinfo=UTC),
        datetime(2026, 9, 4, 11, 0, tzinfo=UTC),
        datetime(2026, 9, 4, 14, 0, tzinfo=UTC),
    ]

    gaps = find_gaps(opens, "1h")

    assert len(gaps) == 1
    assert gaps[0].first_missing_open_time == datetime(2026, 9, 4, 12, 0, tzinfo=UTC)
    assert gaps[0].last_missing_open_time == datetime(2026, 9, 4, 13, 0, tzinfo=UTC)
    assert gaps[0].missing_candles == 2
    assert total_missing_candles(gaps) == 2


def test_classify_known_btcusdc_daily_gap_as_structural() -> None:
    from app.market_data.integrity import classify_gaps

    opens = [
        datetime(2022, 9, 29, 0, 0, tzinfo=UTC),
        datetime(2023, 3, 12, 0, 0, tzinfo=UTC),
    ]

    gaps = classify_gaps(
        find_gaps(opens, "1d"),
        source="binance_spot",
        symbol="BTCUSDC",
    )

    assert len(gaps) == 1
    assert gaps[0].kind == "structural"
    assert gaps[0].first_missing_open_time == datetime(2022, 9, 30, tzinfo=UTC)
    assert gaps[0].last_missing_open_time == datetime(2023, 3, 11, tzinfo=UTC)
    assert gaps[0].missing_candles == 163
    assert total_missing_candles(gaps, kind="structural") == 163
    assert total_missing_candles(gaps, kind="unexpected") == 0


def test_unknown_gap_remains_unexpected() -> None:
    from app.market_data.integrity import classify_gaps

    opens = [
        datetime(2026, 9, 4, 10, 0, tzinfo=UTC),
        datetime(2026, 9, 4, 12, 0, tzinfo=UTC),
    ]

    gaps = classify_gaps(
        find_gaps(opens, "1h"),
        source="binance_spot",
        symbol="BTCUSDC",
    )

    assert len(gaps) == 1
    assert gaps[0].kind == "unexpected"
    assert gaps[0].missing_candles == 1
