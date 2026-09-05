from dataclasses import dataclass, field
from datetime import datetime

EvidenceValue = str | float | int | bool | None


@dataclass(frozen=True, slots=True)
class ResolvedAnchor:
    occurrence_key: str
    anchor_time: datetime
    reference_close: float
    candle_provenance: str
    anchor_kind: str
    anchor_type: str
    anchor_evidence: dict[str, EvidenceValue] = field(default_factory=dict)
    matched_conditions: tuple[dict[str, EvidenceValue], ...] = ()
