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
from app.events.models import TechnicalEvent
from app.events.registry import EVENT_REGISTRY_VERSION
from app.indicators.models import IndicatorSnapshot
from app.indicators.registry import REGISTRY_VERSION
from app.main import app
from app.market_data.models import Candle

START = datetime(2026, 1, 1, tzinfo=UTC)


def _client() -> TestClient:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        for index, close in enumerate((100, 102, 104, 106, 108)):
            time = START + timedelta(days=index)
            session.add(
                Candle(
                    source="binance_spot",
                    symbol="BTCUSDC",
                    timeframe="1d",
                    open_time=time,
                    close_time=time + timedelta(days=1) - timedelta(milliseconds=1),
                    open=Decimal(str(close - 1)),
                    high=Decimal(str(close + 2)),
                    low=Decimal(str(close - 2)),
                    close=Decimal(str(close)),
                    volume=Decimal("100"),
                    quote_volume=Decimal("10000"),
                    trade_count=10,
                    taker_buy_base_volume=Decimal("50"),
                    taker_buy_quote_volume=Decimal("5000"),
                    is_closed=True,
                    provenance="native",
                )
            )
            session.add(
                IndicatorSnapshot(
                    source="binance_spot",
                    symbol="BTCUSDC",
                    timeframe="1d",
                    open_time=time,
                    registry_version=REGISTRY_VERSION,
                    candle_provenance="native",
                    values={"rsi_14": 55.0},
                )
            )
        session.add(
            TechnicalEvent(
                source="binance_spot",
                symbol="BTCUSDC",
                timeframe="1d",
                open_time=START + timedelta(days=1),
                registry_version=EVENT_REGISTRY_VERSION,
                event_type="ema_20_cross_50_up",
                family="trend",
                direction="up",
                candle_provenance="native",
                payload={},
            )
        )
        session.commit()

    def override_db() -> Generator[Session]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db_session] = override_db
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    return TestClient(app)


def test_resolve_and_forward_endpoints() -> None:
    client = _client()
    try:
        with client:
            resolved = client.post(
                "/api/v1/analysis/resolve",
                json={
                    "timeframe": "1d",
                    "anchor": {"kind": "event", "event_type": "ema_20_cross_50_up"},
                    "conditions": [
                        {
                            "kind": "indicator",
                            "indicator_key": "rsi_14",
                            "op": "between",
                            "min_value": 50,
                            "max_value": 60,
                        }
                    ],
                },
            )
            forward = client.post(
                "/api/v1/analysis/forward",
                json={
                    "timeframe": "1d",
                    "context": {
                        "timeframe": "1d",
                        "anchor": {
                            "kind": "event",
                            "event_type": "ema_20_cross_50_up",
                        },
                    },
                    "horizons": [1, 2],
                    "first_hit_up_pct": 2,
                    "first_hit_down_pct": 2,
                },
            )
    finally:
        app.dependency_overrides.clear()

    assert resolved.status_code == 200
    assert resolved.json()["occurrence_count"] == 1
    assert forward.status_code == 200
    payload = forward.json()
    assert payload["engine_version"] == "p6.v1"
    assert payload["anchor_count"] == 1
    assert payload["run_key"] is not None
    assert len(payload["statistics"]) == 2
