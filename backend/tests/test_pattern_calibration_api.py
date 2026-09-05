from collections.abc import Generator
from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.db.base import Base
from app.db.session import get_db_session
from app.main import app
from app.pattern_calibration.models import PatternCalibrationRun, PatternCandidateDiagnostic
from app.pattern_calibration.registry import PATTERN_CALIBRATION_VERSION
from app.patterns.registry import PATTERN_REGISTRY_VERSION
from app.zigzag.registry import ZIGZAG_REGISTRY_VERSION

NOW = datetime(2026, 9, 1, tzinfo=UTC)


def _client() -> TestClient:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(
            PatternCalibrationRun(
                source="binance_spot",
                symbol="BTCUSDC",
                timeframe="1d",
                calibration_version=PATTERN_CALIBRATION_VERSION,
                pattern_registry_version=PATTERN_REGISTRY_VERSION,
                zigzag_registry_version=ZIGZAG_REGISTRY_VERSION,
                p5_candidates=1,
                p5_accepted=1,
                zigzag_candidates=1,
                zigzag_accepted=0,
                created_at=NOW,
            )
        )
        session.add_all(
            [
                PatternCandidateDiagnostic(
                    source="binance_spot",
                    symbol="BTCUSDC",
                    timeframe="1d",
                    calibration_version=PATTERN_CALIBRATION_VERSION,
                    candidate_key="p5candidate",
                    pivot_source="p5_pivots",
                    candidate_family="double",
                    pattern_type="double_top",
                    accepted=True,
                    pattern_key="pattern1",
                    status="confirmed",
                    start_time=NOW,
                    end_time=NOW,
                    detected_at=NOW,
                    rejection_reasons=[],
                    diagnostic_flags=[],
                    metrics={"depth_atr": 2.0},
                    points=[],
                    created_at=NOW,
                ),
                PatternCandidateDiagnostic(
                    source="binance_spot",
                    symbol="BTCUSDC",
                    timeframe="1d",
                    calibration_version=PATTERN_CALIBRATION_VERSION,
                    candidate_key="zigzagcandidate",
                    pivot_source="zigzag_p7c",
                    candidate_family="double",
                    pattern_type="double_top",
                    accepted=False,
                    pattern_key=None,
                    status="rejected",
                    start_time=NOW,
                    end_time=NOW,
                    detected_at=NOW,
                    rejection_reasons=["outer_levels_too_far_apart"],
                    diagnostic_flags=[],
                    metrics={"level_mismatch_atr": 2.2},
                    points=[],
                    created_at=NOW,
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


def test_pattern_calibration_registry_status_candidates_and_summary() -> None:
    client = _client()
    try:
        with client:
            registry = client.get("/api/v1/pattern-calibration/registry")
            status = client.get(
                "/api/v1/pattern-calibration/status",
                params={"timeframe": "1d"},
            )
            candidates = client.get(
                "/api/v1/pattern-calibration/candidates",
                params={"timeframe": "1d", "accepted": "false"},
            )
            summary = client.get(
                "/api/v1/pattern-calibration/summary",
                params={"timeframe": "1d"},
            )
    finally:
        app.dependency_overrides.clear()

    assert registry.status_code == 200
    assert registry.json()["version"] == PATTERN_CALIBRATION_VERSION
    assert status.status_code == 200
    assert status.json()["p5_accepted"] == 1
    assert status.json()["zigzag_accepted"] == 0
    assert candidates.status_code == 200
    assert len(candidates.json()) == 1
    assert candidates.json()[0]["pivot_source"] == "zigzag_p7c"
    assert summary.status_code == 200
    entries = summary.json()["entries"]
    assert len(entries) == 2
