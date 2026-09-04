from collections.abc import Generator
from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.db.base import Base
from app.db.session import get_db_session
from app.events.models import TechnicalEvent
from app.indicators.models import IndicatorSnapshot
from app.main import app


def _client() -> tuple[TestClient, object]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    time = datetime(2026, 9, 4, tzinfo=UTC)
    with Session(engine) as session:
        session.add(
            IndicatorSnapshot(
                source="binance_spot",
                symbol="BTCUSDC",
                timeframe="1d",
                open_time=time,
                registry_version="p4.v1",
                candle_provenance="native",
                values={"rsi_14": 55.0, "ema_20": 100.0},
            )
        )
        session.add(
            TechnicalEvent(
                source="binance_spot",
                symbol="BTCUSDC",
                timeframe="1d",
                open_time=time,
                registry_version="p4.v1",
                event_type="rsi_cross_50_up",
                family="momentum",
                direction="up",
                candle_provenance="native",
                payload={"rsi_14": 55.0, "threshold": 50.0},
            )
        )
        session.commit()

    def override_db() -> Generator[Session]:
        with Session(engine) as session:
            yield session

    settings = Settings(_env_file=None)
    app.dependency_overrides[get_db_session] = override_db
    app.dependency_overrides[get_settings] = lambda: settings
    return TestClient(app), engine


def test_analysis_indicator_and_event_endpoints() -> None:
    client, _ = _client()
    try:
        with client:
            indicators = client.get("/api/v1/analysis/indicators?timeframe=1d&keys=rsi_14")
            events = client.get("/api/v1/analysis/events?timeframe=1d")
            status = client.get("/api/v1/analysis/status?timeframe=1d")
    finally:
        app.dependency_overrides.clear()

    assert indicators.status_code == 200
    assert indicators.json()[0]["values"] == {"rsi_14": 55.0}
    assert events.status_code == 200
    assert events.json()[0]["marker_text"] == "RSI50↑"
    assert status.status_code == 200
    assert status.json()["indicator_snapshots"] == 1
    assert status.json()["events"] == 1


def test_analysis_registry_rejects_unknown_keys() -> None:
    client, _ = _client()
    try:
        with client:
            registry = client.get("/api/v1/analysis/indicators/registry")
            invalid = client.get("/api/v1/analysis/indicators?timeframe=1d&keys=unknown")
    finally:
        app.dependency_overrides.clear()

    assert registry.status_code == 200
    assert any(item["key"] == "ema_200" for item in registry.json())
    assert invalid.status_code == 422
