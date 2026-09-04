from fastapi.testclient import TestClient

from app.main import app


def test_liveness_exposes_canonical_symbol() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "btc-analytics-api",
        "symbol": "BTCUSDC",
    }
