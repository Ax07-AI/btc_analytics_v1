from datetime import datetime

from pydantic import BaseModel

from app.indicators.registry import IndicatorDefinition


class IndicatorDefinitionResponse(BaseModel):
    key: str
    label: str
    family: str
    display: str
    description: str
    default_visible: bool

    @classmethod
    def from_definition(cls, definition: IndicatorDefinition) -> "IndicatorDefinitionResponse":
        return cls(
            key=definition.key,
            label=definition.label,
            family=definition.family,
            display=definition.display,
            description=definition.description,
            default_visible=definition.default_visible,
        )


class IndicatorSnapshotResponse(BaseModel):
    source: str
    symbol: str
    timeframe: str
    open_time: datetime
    registry_version: str
    candle_provenance: str
    values: dict[str, float | None]


class AnalysisStatusResponse(BaseModel):
    source: str
    symbol: str
    timeframe: str
    registry_version: str
    indicator_snapshots: int
    events: int
