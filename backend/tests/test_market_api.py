from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.db.base import Base
from app.db.session import get_db_session
from app.main import app
from app.market_data.binance import SOURCE
from app.market_data.domain import MarketCandle
from app.market_data.repository import MarketDataRepository


def test_market_candles_endpoint_returns_canonical_data() -> None:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    open_time = datetime(2026, 9, 4, 10, 0, tzinfo=UTC)

    with Session(engine) as seed_session:
        MarketDataRepository(seed_session).upsert_candles(
            [
                MarketCandle(
                    source=SOURCE,
                    symbol="BTCUSDC",
                    timeframe="1h",
                    open_time=open_time,
                    close_time=open_time + timedelta(hours=1) - timedelta(milliseconds=1),
                    open=Decimal("100"),
                    high=Decimal("102"),
                    low=Decimal("99"),
                    close=Decimal("101"),
                    volume=Decimal("10"),
                    quote_volume=Decimal("1005"),
                    trade_count=42,
                    taker_buy_base_volume=Decimal("5"),
                    taker_buy_quote_volume=Decimal("502.5"),
                    is_closed=True,
                )
            ]
        )
        seed_session.commit()

    def override_db() -> Generator[Session]:
        with Session(engine) as session:
            yield session

    settings = Settings(_env_file=None)
    app.dependency_overrides[get_db_session] = override_db
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/market/candles?timeframe=1h&limit=20")
            invalid = client.get("/api/v1/market/candles?timeframe=1H")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == 1
    assert payload[0]["symbol"] == "BTCUSDC"
    assert payload[0]["timeframe"] == "1h"
    assert payload[0]["is_closed"] is True
    assert invalid.status_code == 422


def test_market_gaps_endpoint_classifies_known_btcusdc_gap() -> None:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    def candle(open_time: datetime) -> MarketCandle:
        return MarketCandle(
            source=SOURCE,
            symbol="BTCUSDC",
            timeframe="1d",
            open_time=open_time,
            close_time=open_time + timedelta(days=1) - timedelta(milliseconds=1),
            open=Decimal("100"),
            high=Decimal("102"),
            low=Decimal("99"),
            close=Decimal("101"),
            volume=Decimal("10"),
            quote_volume=Decimal("1005"),
            trade_count=42,
            taker_buy_base_volume=Decimal("5"),
            taker_buy_quote_volume=Decimal("502.5"),
            is_closed=True,
        )

    with Session(engine) as seed_session:
        MarketDataRepository(seed_session).upsert_candles(
            [
                candle(datetime(2022, 9, 29, tzinfo=UTC)),
                candle(datetime(2023, 3, 12, tzinfo=UTC)),
            ]
        )
        seed_session.commit()

    def override_db() -> Generator[Session]:
        with Session(engine) as session:
            yield session

    settings = Settings(_env_file=None)
    app.dependency_overrides[get_db_session] = override_db
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/market/gaps?timeframe=1d")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == 1
    assert payload[0]["kind"] == "structural"
    assert payload[0]["missing_candles"] == 163
    assert payload[0]["reason"] is not None
