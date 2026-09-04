from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.market_data.binance import SOURCE
from app.market_data.domain import MarketCandle
from app.market_data.models import Candle
from app.market_data.service import MarketDataService
from app.market_data.timeframes import milliseconds


class FakeBinanceClient:
    def __init__(self, candles: list[MarketCandle], server_time_ms: int) -> None:
        self.candles = candles
        self._server_time_ms = server_time_ms
        self.validated_symbols: list[str] = []

    def validate_symbol(self, symbol: str) -> None:
        self.validated_symbols.append(symbol)

    def server_time_ms(self) -> int:
        return self._server_time_ms

    def klines(
        self,
        *,
        symbol: str,
        timeframe: str,
        server_time_ms: int,
        start_time_ms: int | None = None,
        end_time_ms: int | None = None,
        limit: int = 1000,
    ) -> list[MarketCandle]:
        del server_time_ms
        rows = [
            candle
            for candle in self.candles
            if candle.symbol == symbol and candle.timeframe == timeframe
        ]
        if start_time_ms is not None:
            rows = [candle for candle in rows if milliseconds(candle.open_time) >= start_time_ms]
        if end_time_ms is not None:
            rows = [candle for candle in rows if milliseconds(candle.open_time) <= end_time_ms]
        return rows[:limit]


def _candles() -> list[MarketCandle]:
    start = datetime(2026, 9, 1, tzinfo=UTC)
    rows: list[MarketCandle] = []
    for offset in range(3):
        open_time = start + timedelta(days=offset)
        rows.append(
            MarketCandle(
                source=SOURCE,
                symbol="BTCUSDC",
                timeframe="1d",
                open_time=open_time,
                close_time=open_time + timedelta(days=1) - timedelta(milliseconds=1),
                open=Decimal("100"),
                high=Decimal("110"),
                low=Decimal("90"),
                close=Decimal(str(101 + offset)),
                volume=Decimal("10"),
                quote_volume=Decimal("1000"),
                trade_count=10,
                taker_buy_base_volume=Decimal("5"),
                taker_buy_quote_volume=Decimal("500"),
                is_closed=True,
            )
        )
    return rows


def test_backfill_is_complete_and_replay_is_idempotent() -> None:
    candles = _candles()
    client = FakeBinanceClient(
        candles,
        server_time_ms=milliseconds(candles[-1].close_time + timedelta(days=1)),
    )
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine, expire_on_commit=False) as session:
        service = MarketDataService(
            session=session, client=client, symbol="BTCUSDC"  # type: ignore[arg-type]
        )
        first = service.sync(timeframe="1d", mode="backfill")
        second = service.sync(timeframe="1d", mode="backfill")
        count = session.scalar(select(func.count(Candle.id)))

    assert first.inserted == 3
    assert first.historical_complete is True
    assert first.gap_count == 0
    assert first.structural_gap_count == 0
    assert first.unexpected_gap_count == 0
    assert second.inserted == 0
    assert second.unchanged == 1
    assert count == 3
