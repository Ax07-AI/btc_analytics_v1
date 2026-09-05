from fastapi.testclient import TestClient

from app.main import app


def test_pattern_registry_is_exposed() -> None:
    response = TestClient(app).get("/api/v1/patterns/registry")
    assert response.status_code == 200
    types = {item["pattern_type"] for item in response.json()}
    assert "double_top" in types
    assert "symmetrical_triangle" in types
