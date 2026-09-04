from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.market_data.binance import SOURCE
from app.market_data.domain import MarketCandle
from app.market_data.models import Candle
from app.market_data.repository import MarketDataRepository


def _candle(close: str = "101.0") -> MarketCandle:
    open_time = datetime(2026, 9, 4, 10, 0, tzinfo=UTC)
    return MarketCandle(
        source=SOURCE,
        symbol="BTCUSDC",
        timeframe="1h",
        open_time=open_time,
        close_time=open_time + timedelta(hours=1) - timedelta(milliseconds=1),
        open=Decimal("100.0"),
        high=Decimal("102.0"),
        low=Decimal("99.0"),
        close=Decimal(close),
        volume=Decimal("10.0"),
        quote_volume=Decimal("1005.0"),
        trade_count=42,
        taker_buy_base_volume=Decimal("5.0"),
        taker_buy_quote_volume=Decimal("502.5"),
        is_closed=True,
    )


def test_upsert_is_idempotent_and_updates_changed_source_values() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine, expire_on_commit=False) as session:
        repository = MarketDataRepository(session)
        first = repository.upsert_candles([_candle()])
        session.commit()
        second = repository.upsert_candles([_candle()])
        session.commit()
        changed = repository.upsert_candles([_candle(close="101.5")])
        session.commit()

        count = session.scalar(select(func.count(Candle.id)))
        stored_close = session.scalar(select(Candle.close))

    assert first.inserted == 1
    assert second.unchanged == 1
    assert changed.updated == 1
    assert count == 1
    assert stored_close == Decimal("101.500000000000000000")


def test_native_candle_has_priority_over_synthetic_proxy() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)

    synthetic = replace(
        _candle(close="99.0"),
        provenance="synthetic_proxy",
        source_symbol="BTCBUSD",
        provenance_note="proxy",
    )
    native = _candle(close="101.0")

    with Session(engine, expire_on_commit=False) as session:
        repository = MarketDataRepository(session)
        first = repository.upsert_candles([synthetic])
        promoted = repository.upsert_candles([native])
        rejected_proxy = repository.upsert_candles([synthetic])
        session.commit()
        row = session.scalar(select(Candle))

    assert first.inserted == 1
    assert promoted.updated == 1
    assert rejected_proxy.unchanged == 1
    assert row is not None
    assert row.provenance == "native"
    assert row.close == Decimal("101.000000000000000000")
