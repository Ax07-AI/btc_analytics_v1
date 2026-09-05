from datetime import datetime

from pydantic import BaseModel

from app.pattern_calibration.registry import CalibrationDefinition


class CalibrationRegistryResponse(BaseModel):
    version: str
    description: str
    pivot_sources: list[str]

    @classmethod
    def from_definition(
        cls,
        definition: CalibrationDefinition,
    ) -> "CalibrationRegistryResponse":
        return cls(
            version=definition.version,
            description=definition.description,
            pivot_sources=list(definition.pivot_sources),
        )


class CalibrationStatusResponse(BaseModel):
    source: str
    symbol: str
    timeframe: str
    calibration_version: str
    pattern_registry_version: str
    zigzag_registry_version: str
    p5_candidates: int
    p5_accepted: int
    zigzag_candidates: int
    zigzag_accepted: int
    created_at: datetime


class CandidateDiagnosticResponse(BaseModel):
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
    primary_rejection_reason: str | None
    diagnostic_flags: list[str]
    metrics: dict[str, float | str | None]
    points: list[dict[str, float | str]]


class CalibrationSummaryEntry(BaseModel):
    pivot_source: str
    pattern_type: str
    candidates: int
    accepted: int
    rejected: int
    acceptance_rate: float
    rejection_reasons: dict[str, int]


class CalibrationSummaryResponse(BaseModel):
    symbol: str
    timeframe: str
    calibration_version: str
    entries: list[CalibrationSummaryEntry]
