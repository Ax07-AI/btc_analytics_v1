from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.market_data.models import Candle
from app.patterns.models import ChartPattern, PatternTransition, PricePivot
from app.patterns.registry import PATTERN_REGISTRY_VERSION
from app.patterns.service import PatternBuildService


def _seed_candle(index: int, high: float, low: float, close: float | None = None) -> Candle:
    open_time = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(days=index)
    value = close if close is not None else (high + low) / 2
    return Candle(
        source="binance_spot",
        symbol="BTCUSDC",
        timeframe="1d",
        open_time=open_time,
        close_time=open_time + timedelta(days=1) - timedelta(milliseconds=1),
        open=Decimal(str(value)),
        high=Decimal(str(high)),
        low=Decimal(str(low)),
        close=Decimal(str(value)),
        volume=Decimal("1"),
        quote_volume=Decimal("1"),
        trade_count=1,
        taker_buy_base_volume=Decimal("0.5"),
        taker_buy_quote_volume=Decimal("0.5"),
        is_closed=True,
        provenance="native",
    )


def test_pattern_rebuild_persists_pivots_patterns_and_transitions() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    highs = [100, 101, 103, 110, 104, 101, 100, 102, 103, 108.5, 103, 99, 96, 94]
    lows = [95, 96, 97, 100, 96, 93, 90, 94, 97, 100, 96, 92, 88, 87]
    with Session(engine) as session:
        session.add_all(
            [
                _seed_candle(
                    index,
                    high,
                    low,
                    close=(89 if index == 12 else None),
                )
                for index, (high, low) in enumerate(zip(highs, lows, strict=True))
            ]
        )
        session.commit()
        result = PatternBuildService(session=session, symbol="BTCUSDC").rebuild(
            timeframe="1d"
        )
        assert result.registry_version == PATTERN_REGISTRY_VERSION
        assert result.pivots > 0
        assert int(session.scalar(select(func.count(PricePivot.id))) or 0) == result.pivots
        assert int(session.scalar(select(func.count(ChartPattern.id))) or 0) == result.patterns
        assert (
            int(session.scalar(select(func.count(PatternTransition.id))) or 0)
            == result.transitions
        )
