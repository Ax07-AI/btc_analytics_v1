from datetime import datetime

from pydantic import BaseModel

from app.events.registry import EventDefinition


class EventDefinitionResponse(BaseModel):
    event_type: str
    label: str
    family: str
    direction: str
    marker_position: str
    marker_shape: str
    marker_text: str

    @classmethod
    def from_definition(cls, definition: EventDefinition) -> "EventDefinitionResponse":
        return cls(
            event_type=definition.event_type,
            label=definition.label,
            family=definition.family,
            direction=definition.direction,
            marker_position=definition.marker_position,
            marker_shape=definition.marker_shape,
            marker_text=definition.marker_text,
        )


class TechnicalEventResponse(BaseModel):
    source: str
    symbol: str
    timeframe: str
    open_time: datetime
    registry_version: str
    event_type: str
    label: str
    family: str
    direction: str
    candle_provenance: str
    marker_position: str
    marker_shape: str
    marker_text: str
    payload: dict[str, float | str | None]
