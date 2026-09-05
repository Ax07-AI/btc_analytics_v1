from datetime import datetime

from pydantic import BaseModel

from app.zigzag.registry import ZigZagDefinition


class ZigZagDefinitionResponse(BaseModel):
    key: str
    label: str
    description: str
    atr_period: int
    reversal_atr: float
    registry_version: str

    @classmethod
    def from_definition(
        cls,
        definition: ZigZagDefinition,
        *,
        registry_version: str,
    ) -> "ZigZagDefinitionResponse":
        return cls(
            key=definition.key,
            label=definition.label,
            description=definition.description,
            atr_period=definition.atr_period,
            reversal_atr=definition.reversal_atr,
            registry_version=registry_version,
        )


class ZigZagSwingResponse(BaseModel):
    kind: str
    pivot_time: datetime
    confirmed_at: datetime
    price: float
    atr_at_pivot: float
    reversal_threshold: float
    amplitude_pct: float | None
    amplitude_atr: float | None
    bars_from_previous: int | None
    candle_provenance: str
    confirmation_candle_provenance: str


class ZigZagStatusResponse(BaseModel):
    source: str
    symbol: str
    timeframe: str
    registry_version: str
    atr_period: int
    reversal_atr: float
    swings: int
    highs: int
    lows: int
    first_pivot_time: datetime | None
    last_pivot_time: datetime | None
    last_confirmed_at: datetime | None
