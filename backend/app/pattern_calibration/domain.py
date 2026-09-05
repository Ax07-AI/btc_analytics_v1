from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class CandidateDiagnostic:
    candidate_key: str
    pivot_source: str
    candidate_family: str
    pattern_type: str
    accepted: bool
    pattern_key: str | None
    status: str
    start_time: datetime
    end_time: datetime
    detected_at: datetime
    rejection_reasons: list[str]
    diagnostic_flags: list[str]
    metrics: dict[str, float | str | None]
    points: list[dict[str, float | str]]
