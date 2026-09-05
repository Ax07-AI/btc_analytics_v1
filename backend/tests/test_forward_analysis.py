from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.contexts.schemas import AnchorSpec, ConditionSpec, ContextResolveRequest
from app.contexts.service import ContextResolver
from app.db.base import Base
from app.events.models import TechnicalEvent
from app.events.registry import EVENT_REGISTRY_VERSION
from app.forward_analysis.engine import aggregate_outcomes, compute_anchor_outcomes
from app.forward_analysis.models import AnalysisRun
from app.forward_analysis.schemas import ForwardAnalysisRequest
from app.forward_analysis.service import ForwardAnalysisService
from app.indicators.models import IndicatorSnapshot
from app.indicators.registry import REGISTRY_VERSION
from app.market_data.models import Candle
from app.patterns.models import ChartPattern, PatternTransition
from app.patterns.registry import PATTERN_REGISTRY_VERSION
from app.sequences.schemas import SequenceResolveRequest, SequenceStepSpec
from app.sequences.service import SequenceResolver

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


def _candle(
    day: int,
    close: float,
    *,
    high: float | None = None,
    low: float | None = None,
) -> Candle:
    open_time = START + timedelta(days=day)
    return Candle(
        source=SOURCE,
        symbol=SYMBOL,
        timeframe=TF,
        open_time=open_time,
        close_time=open_time + timedelta(days=1) - timedelta(milliseconds=1),
        open=Decimal(str(close - 1)),
        high=Decimal(str(high if high is not None else close + 1)),
        low=Decimal(str(low if low is not None else close - 1)),
        close=Decimal(str(close)),
        volume=Decimal("100"),
        quote_volume=Decimal("10000"),
        trade_count=100,
        taker_buy_base_volume=Decimal("50"),
        taker_buy_quote_volume=Decimal("5000"),
        is_closed=True,
        provenance="native",
    )


def _seed(session: Session) -> None:
    closes = [100, 101, 102, 103, 104, 106, 105, 109, 108, 111, 110, 112]
    candles = [_candle(index, close) for index, close in enumerate(closes)]
    session.add_all(candles)
    for index, _close in enumerate(closes):
        session.add(
            IndicatorSnapshot(
                source=SOURCE,
                symbol=SYMBOL,
                timeframe=TF,
                open_time=START + timedelta(days=index),
                registry_version=REGISTRY_VERSION,
                candle_provenance="native",
                values={"rsi_14": 58.0 if index == 4 else 45.0, "adx_14": 28.0},
            )
        )
    session.add_all(
        [
            TechnicalEvent(
                source=SOURCE,
                symbol=SYMBOL,
                timeframe=TF,
                open_time=START + timedelta(days=2),
                registry_version=EVENT_REGISTRY_VERSION,
                event_type="rsi_cross_50_up",
                family="momentum",
                direction="up",
                candle_provenance="native",
                payload={},
            ),
            TechnicalEvent(
                source=SOURCE,
                symbol=SYMBOL,
                timeframe=TF,
                open_time=START + timedelta(days=4),
                registry_version=EVENT_REGISTRY_VERSION,
                event_type="ema_20_cross_50_up",
                family="trend",
                direction="up",
                candle_provenance="native",
                payload={},
            ),
        ]
    )
    session.add(
        ChartPattern(
            source=SOURCE,
            symbol=SYMBOL,
            timeframe=TF,
            registry_version=PATTERN_REGISTRY_VERSION,
            pattern_key="pattern-1",
            pattern_type="ascending_triangle",
            family="consolidation",
            direction="up",
            status="confirmed",
            start_time=START,
            detected_at=START + timedelta(days=1),
            end_time=START + timedelta(days=3),
            confirmed_at=START + timedelta(days=3),
            failed_at=None,
            invalidated_at=None,
            breakout_level=Decimal("102"),
            candle_provenance="native",
            points=[],
            segments=[],
            metadata_json={"quality_score": 82.0},
        )
    )
    session.add(
        PatternTransition(
            source=SOURCE,
            symbol=SYMBOL,
            timeframe=TF,
            registry_version=PATTERN_REGISTRY_VERSION,
            pattern_key="pattern-1",
            pattern_type="ascending_triangle",
            status="confirmed",
            occurred_at=START + timedelta(days=3),
            candle_provenance="native",
            payload={"breakout_strength_atr": 1.1},
        )
    )
    session.commit()


def test_context_resolves_event_with_indicator_and_recent_pattern() -> None:
    engine = _engine()
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        _seed(session)
        request = ContextResolveRequest(
            timeframe=TF,
            anchor=AnchorSpec(kind="event", event_type="ema_20_cross_50_up"),
            conditions=[
                ConditionSpec(
                    kind="indicator",
                    indicator_key="rsi_14",
                    op="between",
                    min_value=50,
                    max_value=60,
                ),
                ConditionSpec(
                    kind="pattern_transition",
                    pattern_type="ascending_triangle",
                    status="confirmed",
                    within_previous_bars=2,
                    min_quality_score=80,
                ),
            ],
        )
        rows = ContextResolver(session, symbol=SYMBOL).resolve(request)
        assert len(rows) == 1
        assert rows[0].anchor_time == START + timedelta(days=4)
        assert rows[0].reference_close == 104.0
        assert len(rows[0].matched_conditions) == 2


def test_sequence_resolves_ordered_events() -> None:
    engine = _engine()
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        _seed(session)
        request = SequenceResolveRequest(
            timeframe=TF,
            steps=[
                SequenceStepSpec(item=AnchorSpec(kind="event", event_type="rsi_cross_50_up")),
                SequenceStepSpec(
                    item=AnchorSpec(kind="event", event_type="ema_20_cross_50_up"),
                    within_bars=3,
                ),
            ],
            final_conditions=[
                ConditionSpec(kind="indicator", indicator_key="adx_14", op="gt", value=25)
            ],
        )
        rows = SequenceResolver(session, symbol=SYMBOL).resolve(request)
        assert len(rows) == 1
        assert [step.occurred_at for step in rows[0].steps] == [
            START + timedelta(days=2),
            START + timedelta(days=4),
        ]
        assert rows[0].anchor.anchor_time == START + timedelta(days=4)


def test_forward_engine_computes_metrics_and_ambiguous_first_hit() -> None:
    anchor = _candle(0, 100)
    future = [
        _candle(1, 101, high=103, low=99),
        _candle(2, 102, high=104, low=97),
        _candle(3, 105, high=106, low=101),
    ]
    result = compute_anchor_outcomes(
        occurrence_key="x",
        anchor=anchor,
        future=future,
        horizons=[1, 3],
        first_hit_up_pct=2,
        first_hit_down_pct=2,
    )
    one = result.outcomes[0]
    three = result.outcomes[1]
    assert one.complete is True
    assert round(one.forward_return_pct or 0, 6) == 1.0
    assert round(one.max_upside_pct or 0, 6) == 3.0
    assert one.first_hit == "up"
    assert three.first_hit == "up"

    ambiguous = compute_anchor_outcomes(
        occurrence_key="y",
        anchor=anchor,
        future=[_candle(1, 100, high=103, low=97)],
        horizons=[1],
        first_hit_up_pct=2,
        first_hit_down_pct=2,
    )
    assert ambiguous.outcomes[0].first_hit == "ambiguous_same_candle"


def test_forward_service_censors_end_of_series_and_persists_run() -> None:
    engine = _engine()
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        _seed(session)
        context = ContextResolveRequest(
            timeframe=TF,
            anchor=AnchorSpec(kind="event", event_type="ema_20_cross_50_up"),
        )
        request = ForwardAnalysisRequest(
            timeframe=TF,
            context=context,
            horizons=[1, 5, 20],
            first_hit_up_pct=2,
            first_hit_down_pct=2,
        )
        run_key, kind, anchors, outcomes, stats = ForwardAnalysisService(
            session, symbol=SYMBOL
        ).run(request)
        assert kind == "context"
        assert run_key is not None
        assert len(anchors) == 1
        assert outcomes[0].outcomes[-1].complete is False
        assert outcomes[0].outcomes[-1].incomplete_reason == "end_of_series"
        assert stats[-1].complete_occurrences == 0
        assert session.query(AnalysisRun).count() == 1


def test_aggregate_excludes_incomplete_outcomes() -> None:
    anchor = _candle(0, 100)
    complete = compute_anchor_outcomes(
        occurrence_key="a",
        anchor=anchor,
        future=[_candle(1, 110)],
        horizons=[1],
        first_hit_up_pct=None,
        first_hit_down_pct=None,
    )
    incomplete = compute_anchor_outcomes(
        occurrence_key="b",
        anchor=anchor,
        future=[],
        horizons=[1],
        first_hit_up_pct=None,
        first_hit_down_pct=None,
    )
    stats = aggregate_outcomes([complete, incomplete], [1])[0]
    assert stats.total_occurrences == 2
    assert stats.complete_occurrences == 1
    assert stats.mean_return_pct == 10.000000000000009
