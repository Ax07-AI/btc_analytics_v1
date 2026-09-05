from dataclasses import dataclass

PATTERN_CALIBRATION_VERSION = "p8.v1"
PIVOT_SOURCE_P5 = "p5_pivots"
PIVOT_SOURCE_ZIGZAG = "zigzag_p7c"
PIVOT_SOURCES = (PIVOT_SOURCE_P5, PIVOT_SOURCE_ZIGZAG)


@dataclass(frozen=True, slots=True)
class CalibrationDefinition:
    version: str
    description: str
    pivot_sources: tuple[str, ...]


CALIBRATION_DEFINITION = CalibrationDefinition(
    version=PATTERN_CALIBRATION_VERSION,
    description=(
        "Diagnostic layer that applies the unchanged P5.v2 pattern rules to both "
        "canonical P5 pivots and causal P7C ZigZag swings. It records accepted "
        "candidates, rejected candidates, metrics and rejection reasons without "
        "changing the production P5 registry."
    ),
    pivot_sources=PIVOT_SOURCES,
)
