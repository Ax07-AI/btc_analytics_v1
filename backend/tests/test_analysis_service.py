from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.events.models import TechnicalEvent
from app.indicators.models import IndicatorSnapshot
from app.indicators.service import AnalysisBuildService
from app.market_data.models import Candle


def _seed(session: Session, count: int = 260) -> None:
    start = datetime(2024, 1, 1, tzinfo=UTC)
    for index in range(count):
        close = Decimal(100 + (index % 40) - 20) + Decimal(index) / Decimal(10)
        time = start + timedelta(days=index)
        session.add(
            Candle(
                source="binance_spot",
                symbol="BTCUSDC",
                timeframe="1d",
                open_time=time,
                close_time=time + timedelta(days=1) - timedelta(milliseconds=1),
                open=close - Decimal("0.5"),
                high=close + Decimal("2"),
                low=close - Decimal("2"),
                close=close,
                volume=Decimal(100 + (index % 10) * 20),
                quote_volume=Decimal("10000"),
                trade_count=10,
                taker_buy_base_volume=Decimal("50"),
                taker_buy_quote_volume=Decimal("5000"),
                is_closed=True,
                provenance="native",
            )
        )
    session.commit()


def test_rebuild_is_replaceable_and_persists_events() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        _seed(session)
        service = AnalysisBuildService(session=session, symbol="BTCUSDC")
        first = service.rebuild(timeframe="1d")
        session.commit()
        second = service.rebuild(timeframe="1d")
        session.commit()

        indicator_count = session.scalar(select(func.count(IndicatorSnapshot.id)))
        event_count = session.scalar(select(func.count(TechnicalEvent.id)))

    assert first.indicator_snapshots == 260
    assert second.indicator_snapshots == 260
    assert indicator_count == 260
    assert first.events > 0
    assert event_count == second.events
