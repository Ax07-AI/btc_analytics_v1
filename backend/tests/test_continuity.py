from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.market_data.binance import SOURCE
from app.market_data.continuity import MarketContinuityService
from app.market_data.domain import MarketCandle
from app.market_data.models import Candle
from app.market_data.repository import MarketDataRepository


class FakeArchiveClient:
    def __init__(self, rows: list[MarketCandle]) -> None:
        self.rows = rows
        self.calls: list[tuple[str, str, int, int]] = []

    def monthly_klines(
        self, *, symbol: str, timeframe: str, year: int, month: int
    ) -> list[MarketCandle]:
        self.calls.append((symbol, timeframe, year, month))
        return [
            row
            for row in self.rows
            if row.symbol == symbol
            and row.timeframe == timeframe
            and row.open_time.year == year
            and row.open_time.month == month
        ]


def _row(symbol: str, open_time: datetime, close: str = "100") -> MarketCandle:
    return MarketCandle(
        source=SOURCE,
        symbol=symbol,
        timeframe="1d",
        open_time=open_time,
        close_time=open_time + timedelta(days=1) - timedelta(milliseconds=1),
        open=Decimal(close),
        high=Decimal(close) + 1,
        low=Decimal(close) - 1,
        close=Decimal(close),
        volume=Decimal("10"),
        quote_volume=Decimal("1000"),
        trade_count=10,
        taker_buy_base_volume=Decimal("5"),
        taker_buy_quote_volume=Decimal("500"),
        is_closed=True,
    )


def test_continuity_fills_only_structural_gap_with_proxy_provenance() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    proxy_rows = [
        _row("BTCBUSD", datetime(2022, 9, 30, tzinfo=UTC), "19000"),
        _row("BTCBUSD", datetime(2022, 10, 1, tzinfo=UTC), "19100"),
    ]
    client = FakeArchiveClient(proxy_rows)

    with Session(engine, expire_on_commit=False) as session:
        repository = MarketDataRepository(session)
        repository.upsert_candles(
            [
                _row("BTCUSDC", datetime(2022, 9, 29, tzinfo=UTC), "18800"),
                _row("BTCUSDC", datetime(2022, 10, 2, tzinfo=UTC), "19200"),
            ]
        )
        session.commit()
        service = MarketContinuityService(
            session=session,
            archive_client=client,  # type: ignore[arg-type]
            symbol="BTCUSDC",
        )
        result = service.fill(timeframe="1d")
        rows = list(session.scalars(select(Candle).order_by(Candle.open_time)))

    assert result.inserted == 2
    assert result.gap_count == 0
    assert result.structural_gap_count == 0
    assert len(rows) == 4
    synthetic = [row for row in rows if row.provenance == "synthetic_proxy"]
    assert len(synthetic) == 2
    assert all(row.source_symbol == "BTCBUSD" for row in synthetic)
