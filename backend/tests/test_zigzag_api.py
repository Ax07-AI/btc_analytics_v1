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
from app.zigzag.models import ZigZagSwing
from app.zigzag.registry import ZIGZAG_REGISTRY_VERSION

START = datetime(2026, 1, 1, tzinfo=UTC)


def _client() -> TestClient:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all(
            [
                ZigZagSwing(
                    source="binance_spot",
                    symbol="BTCUSDC",
                    timeframe="1d",
                    registry_version=ZIGZAG_REGISTRY_VERSION,
                    kind="low",
                    pivot_time=START,
                    confirmed_at=START + timedelta(days=2),
                    price=Decimal("100"),
                    atr_at_pivot=Decimal("2"),
                    reversal_threshold=Decimal("4"),
                    amplitude_pct=None,
                    amplitude_atr=None,
                    bars_from_previous=None,
                    candle_provenance="native",
                    confirmation_candle_provenance="native",
                    candle_index=10,
                    confirmed_index=12,
                ),
                ZigZagSwing(
                    source="binance_spot",
                    symbol="BTCUSDC",
                    timeframe="1d",
                    registry_version=ZIGZAG_REGISTRY_VERSION,
                    kind="high",
                    pivot_time=START + timedelta(days=4),
                    confirmed_at=START + timedelta(days=6),
                    price=Decimal("110"),
                    atr_at_pivot=Decimal("2.5"),
                    reversal_threshold=Decimal("5"),
                    amplitude_pct=Decimal("10"),
                    amplitude_atr=Decimal("5"),
                    bars_from_previous=4,
                    candle_provenance="native",
                    confirmation_candle_provenance="synthetic_proxy",
                    candle_index=14,
                    confirmed_index=16,
                ),
            ]
        )
        session.commit()

    def override_db() -> Generator[Session]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db_session] = override_db
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    return TestClient(app)


def test_zigzag_registry_and_causal_filter() -> None:
    client = _client()
    try:
        with client:
            registry = client.get("/api/v1/zigzag/registry")
            swings = client.get(
                "/api/v1/zigzag/swings",
                params={
                    "timeframe": "1d",
                    "confirmed_before": (START + timedelta(days=3)).isoformat(),
                },
            )
            status = client.get("/api/v1/zigzag/status", params={"timeframe": "1d"})
    finally:
        app.dependency_overrides.clear()

    assert registry.status_code == 200
    assert registry.json()["key"] == "zigzag_atr_14_2"
    assert registry.json()["reversal_atr"] == 2.0
    assert swings.status_code == 200
    assert len(swings.json()) == 1
    assert swings.json()[0]["kind"] == "low"
    assert status.status_code == 200
    assert status.json()["swings"] == 2
    assert status.json()["highs"] == 1
    assert status.json()["lows"] == 1
