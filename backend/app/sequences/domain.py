from dataclasses import dataclass
from datetime import datetime

from app.contexts.domain import EvidenceValue, ResolvedAnchor


@dataclass(frozen=True, slots=True)
class SequenceStepOccurrence:
    step_index: int
    occurred_at: datetime
    kind: str
    item_type: str
    evidence: dict[str, EvidenceValue]


@dataclass(frozen=True, slots=True)
class ResolvedSequence:
    anchor: ResolvedAnchor
    steps: tuple[SequenceStepOccurrence, ...]
