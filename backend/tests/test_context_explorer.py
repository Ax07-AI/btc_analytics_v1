from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.contexts.schemas import AnchorSpec, ContextResolveRequest
from app.db.base import Base
from app.explorer.repository import AnalysisDefinitionRepository
from app.explorer.schemas import (
    AnalysisDefinitionDuplicateRequest,
    AnalysisDefinitionPayload,
    AnalysisDefinitionUpdateRequest,
)
from app.explorer.service import AnalysisDefinitionService, RunComparisonService
from app.forward_analysis.repository import AnalysisRunRepository
from app.forward_analysis.schemas import ForwardAnalysisRequest, ResolvedAnchorInput
from app.forward_analysis.service import ForwardAnalysisService
from app.market_data.models import Candle

SOURCE = "binance_spot"
SYMBOL = "BTCUSDC"
TF = "1d"
START = datetime(2026, 1, 1, tzinfo=UTC)


def _engine():
    return create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )


def _payload(*, horizons: list[int] | None = None) -> AnalysisDefinitionPayload:
    return AnalysisDefinitionPayload(
        name="EMA cross context",
        description="Reusable context",
        timeframe=TF,
        context=ContextResolveRequest(
            timeframe=TF,
            anchor=AnchorSpec(kind="event", event_type="ema_20_cross_50_up"),
        ),
        horizons=horizons or [1, 3, 5],
        first_hit_up_pct=2,
        first_hit_down_pct=2,
        anchor_provenance_filter="native_only",
    )


def _candle(day: int, close: float, provenance: str) -> Candle:
    open_time = START + timedelta(days=day)
    return Candle(
        source=SOURCE,
        symbol=SYMBOL,
        timeframe=TF,
        open_time=open_time,
        close_time=open_time + timedelta(days=1) - timedelta(milliseconds=1),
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
        provenance=provenance,
    )


def test_definition_revisions_duplicate_and_archive() -> None:
    engine = _engine()
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        service = AnalysisDefinitionService(session, symbol=SYMBOL)
        row, revision = service.create(_payload())
        assert row.current_revision == 1
        assert revision.anchor_provenance_filter == "native_only"

        update = AnalysisDefinitionUpdateRequest(
            **_payload(horizons=[1, 5, 10]).model_dump(),
            expected_revision=1,
        )
        second = service.update(row, update)
        assert row.current_revision == 2
        assert second.revision == 2
        assert second.horizons == [1, 5, 10]

        duplicate, duplicate_revision = service.duplicate(
            row,
            AnalysisDefinitionDuplicateRequest(name="EMA cross copy", revision=1),
        )
        assert duplicate.current_revision == 1
        assert duplicate.parent_definition_key == row.definition_key
        assert duplicate.parent_revision == 1
        assert duplicate_revision.horizons == [1, 3, 5]

        repository = AnalysisDefinitionRepository(session)
        repository.set_archived(row, True)
        session.commit()
        with pytest.raises(ValueError, match="Archived definitions"):
            service.update(
                row,
                AnalysisDefinitionUpdateRequest(
                    **_payload().model_dump(),
                    expected_revision=2,
                ),
            )


def test_revision_conflict_is_detected() -> None:
    engine = _engine()
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        service = AnalysisDefinitionService(session, symbol=SYMBOL)
        row, _ = service.create(_payload())
        update = AnalysisDefinitionUpdateRequest(
            **_payload().model_dump(),
            expected_revision=2,
        )
        with pytest.raises(ValueError, match="Revision conflict"):
            service.update(row, update)


def test_forward_anchor_provenance_filter_and_run_metadata() -> None:
    engine = _engine()
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all(
            [
                _candle(0, 100, "native"),
                _candle(1, 102, "native"),
                _candle(2, 200, "synthetic_proxy"),
                _candle(3, 202, "synthetic_proxy"),
            ]
        )
        session.commit()
        request = ForwardAnalysisRequest(
            timeframe=TF,
            anchors=[
                ResolvedAnchorInput(
                    occurrence_key="native",
                    anchor_time=START,
                    reference_close=100,
                    candle_provenance="native",
                ),
                ResolvedAnchorInput(
                    occurrence_key="synthetic",
                    anchor_time=START + timedelta(days=2),
                    reference_close=200,
                    candle_provenance="synthetic_proxy",
                ),
            ],
            horizons=[1],
            persist_run=True,
            anchor_provenance_filter="native_only",
        )
        run_key, _, anchors, outcomes, statistics = ForwardAnalysisService(
            session, symbol=SYMBOL
        ).run(request)
        assert run_key is not None
        assert [anchor.occurrence_key for anchor in anchors] == ["native"]
        assert len(outcomes) == 1
        assert statistics[0].total_occurrences == 1
        stored = AnalysisRunRepository(session).get(run_key)
        assert stored is not None
        assert stored.anchor_provenance_filter == "native_only"


def test_compare_runs_aligns_common_horizons_and_warns_on_provenance() -> None:
    engine = _engine()
    Base.metadata.create_all(engine)
    summary_a = {
        "statistics": [
            {
                "horizon": 1,
                "complete_occurrences": 10,
                "incomplete_occurrences": 0,
                "positive_returns": 6,
                "negative_returns": 4,
                "mean_return_pct": 1.2,
                "median_return_pct": 0.8,
                "p25_return_pct": -0.4,
                "p75_return_pct": 2.0,
                "mean_max_upside_pct": 3.0,
                "mean_max_downside_pct": -2.0,
                "first_hit_counts": {"up": 6, "down": 4},
            },
            {
                "horizon": 5,
                "complete_occurrences": 10,
                "incomplete_occurrences": 0,
                "positive_returns": 7,
                "negative_returns": 3,
                "mean_return_pct": 2.2,
                "median_return_pct": 1.8,
                "p25_return_pct": -0.2,
                "p75_return_pct": 3.0,
                "mean_max_upside_pct": 5.0,
                "mean_max_downside_pct": -3.0,
                "first_hit_counts": {"up": 7, "down": 3},
            },
        ]
    }
    summary_b = {
        "statistics": [
            {
                "horizon": 5,
                "complete_occurrences": 8,
                "incomplete_occurrences": 1,
                "positive_returns": 4,
                "negative_returns": 4,
                "mean_return_pct": 0.2,
                "median_return_pct": 0.1,
                "p25_return_pct": -1.0,
                "p75_return_pct": 1.4,
                "mean_max_upside_pct": 4.0,
                "mean_max_downside_pct": -4.0,
                "first_hit_counts": {"up": 4, "down": 4},
            }
        ]
    }
    with Session(engine) as session:
        repository = AnalysisRunRepository(session)
        first = repository.create(
            symbol=SYMBOL,
            timeframe=TF,
            engine_version="p6.v1",
            query_kind="context",
            definition={},
            horizons=[1, 5],
            thresholds={},
            anchor_count=10,
            summary=summary_a,
            anchor_provenance_filter="all",
        )
        second = repository.create(
            symbol=SYMBOL,
            timeframe=TF,
            engine_version="p6.v1",
            query_kind="context",
            definition={},
            horizons=[5],
            thresholds={},
            anchor_count=9,
            summary=summary_b,
            anchor_provenance_filter="native_only",
        )
        session.commit()
        result = RunComparisonService(session).compare([first.run_key, second.run_key])
        assert result.comparable_horizons == [5]
        assert "anchor provenance filters differ" in result.warnings
        assert result.horizons[0].entries[0].mean_return_pct == 2.2
        assert result.horizons[0].entries[1].incomplete_occurrences == 1
