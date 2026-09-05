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
        for index, close in enumerate((100, 102, 104, 106)):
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


def _definition_json() -> dict[str, object]:
    return {
        "name": "Saved EMA context",
        "description": "API lifecycle",
        "timeframe": "1d",
        "context": {
            "timeframe": "1d",
            "anchor": {"kind": "event", "event_type": "ema_20_cross_50_up"},
        },
        "horizons": [1, 2],
        "first_hit_up_pct": 2,
        "first_hit_down_pct": 2,
        "anchor_provenance_filter": "native_only",
    }


def test_definition_api_lifecycle_and_linked_run() -> None:
    client = _client()
    try:
        with client:
            created = client.post("/api/v1/analysis/definitions", json=_definition_json())
            assert created.status_code == 201
            definition_key = created.json()["definition_key"]

            revised_payload = _definition_json() | {
                "name": "Saved EMA context v2",
                "horizons": [1, 3],
                "expected_revision": 1,
            }
            revised = client.put(
                f"/api/v1/analysis/definitions/{definition_key}",
                json=revised_payload,
            )
            assert revised.status_code == 200
            assert revised.json()["current_revision"] == 2

            revisions = client.get(
                f"/api/v1/analysis/definitions/{definition_key}/revisions"
            )
            assert revisions.status_code == 200
            assert [item["revision"] for item in revisions.json()["revisions"]] == [2, 1]

            executed = client.post(
                f"/api/v1/analysis/definitions/{definition_key}/run",
                json={"revision": 1, "persist_run": True},
            )
            assert executed.status_code == 200
            result = executed.json()["result"]
            assert result["anchor_count"] == 1
            run_key = result["run_key"]
            assert run_key is not None

            stored = client.get(f"/api/v1/analysis/runs/{run_key}")
            assert stored.status_code == 200
            assert stored.json()["saved_definition_key"] == definition_key
            assert stored.json()["saved_definition_revision"] == 1
            assert stored.json()["anchor_provenance_filter"] == "native_only"

            listed = client.get("/api/v1/analysis/runs", params={"limit": 10})
            assert listed.status_code == 200
            assert listed.json()["total"] == 1

            duplicated = client.post(
                f"/api/v1/analysis/definitions/{definition_key}/duplicate",
                json={"name": "Copy", "revision": 1},
            )
            assert duplicated.status_code == 201
            assert duplicated.json()["parent_definition_key"] == definition_key
            assert duplicated.json()["parent_revision"] == 1

            archived = client.post(
                f"/api/v1/analysis/definitions/{definition_key}/archive",
                json={"archived": True},
            )
            assert archived.status_code == 200
            assert archived.json()["is_archived"] is True
    finally:
        app.dependency_overrides.clear()
