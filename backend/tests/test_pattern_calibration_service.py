from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.market_data.models import Candle
from app.pattern_calibration.models import PatternCalibrationRun, PatternCandidateDiagnostic
from app.pattern_calibration.service import PatternCalibrationService
from app.patterns.models import PricePivot
from app.patterns.registry import PATTERN_REGISTRY_VERSION
from app.zigzag.models import ZigZagSwing
from app.zigzag.registry import ZIGZAG_REGISTRY_VERSION

START = datetime(2026, 1, 1, tzinfo=UTC)


def _candle(
    index: int,
    close: float,
    *,
    high: float | None = None,
    low: float | None = None,
) -> Candle:
    open_time = START + timedelta(days=index)
    return Candle(
        source="binance_spot",
        symbol="BTCUSDC",
        timeframe="1d",
        open_time=open_time,
        close_time=open_time + timedelta(days=1) - timedelta(milliseconds=1),
        open=Decimal(str(close)),
        high=Decimal(str(high if high is not None else close + 1)),
        low=Decimal(str(low if low is not None else close - 1)),
        close=Decimal(str(close)),
        volume=Decimal("100"),
        quote_volume=Decimal("100"),
        trade_count=1,
        taker_buy_base_volume=Decimal("50"),
        taker_buy_quote_volume=Decimal("50"),
        is_closed=True,
        provenance="native",
    )


def test_calibration_rebuild_persists_snapshot_and_diagnostics() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        rows: list[Candle] = []
        for index in range(55):
            close = 80 + index * 0.7 if index < 30 else 101
            rows.append(_candle(index, close))
        rows[30] = _candle(30, 105, high=110, low=104)
        rows[35] = _candle(35, 97, high=99, low=95)
        rows[42] = _candle(42, 105, high=109.5, low=104)
        rows[45] = _candle(45, 93, high=96, low=92)
        session.add_all(rows)
        for index, kind, price in [(30, "high", 110), (35, "low", 95), (42, "high", 109.5)]:
            session.add(
                PricePivot(
                    source="binance_spot",
                    symbol="BTCUSDC",
                    timeframe="1d",
                    registry_version=PATTERN_REGISTRY_VERSION,
                    kind=kind,
                    pivot_time=rows[index].open_time,
                    confirmed_at=rows[index + 3].open_time,
                    price=Decimal(str(price)),
                    candle_provenance="native",
                    candle_index=index,
                )
            )
        for index, kind, price in [(30, "high", 110), (35, "low", 95), (42, "high", 120)]:
            session.add(
                ZigZagSwing(
                    source="binance_spot",
                    symbol="BTCUSDC",
                    timeframe="1d",
                    registry_version=ZIGZAG_REGISTRY_VERSION,
                    kind=kind,
                    pivot_time=rows[index].open_time,
                    confirmed_at=rows[index + 3].open_time,
                    price=Decimal(str(price)),
                    atr_at_pivot=Decimal("2"),
                    reversal_threshold=Decimal("4"),
                    amplitude_pct=None,
                    amplitude_atr=None,
                    bars_from_previous=None,
                    candle_provenance="native",
                    confirmation_candle_provenance="native",
                    candle_index=index,
                    confirmed_index=index + 3,
                )
            )
        session.commit()

        result = PatternCalibrationService(session=session, symbol="BTCUSDC").rebuild(
            timeframe="1d"
        )

        assert result.p5_candidates == 1
        assert result.p5_accepted == 1
        assert result.zigzag_candidates == 1
        assert result.zigzag_accepted == 0
        assert int(session.scalar(select(func.count(PatternCalibrationRun.id))) or 0) == 1
        assert (
            int(session.scalar(select(func.count(PatternCandidateDiagnostic.id))) or 0)
            == 2
        )
