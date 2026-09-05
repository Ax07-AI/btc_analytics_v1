from dataclasses import dataclass

ZIGZAG_REGISTRY_VERSION = "p7c.v1"
ZIGZAG_ATR_PERIOD = 14
ZIGZAG_REVERSAL_ATR = 2.0


@dataclass(frozen=True, slots=True)
class ZigZagDefinition:
    key: str
    label: str
    description: str
    atr_period: int
    reversal_atr: float


ZIGZAG_DEFINITION = ZigZagDefinition(
    key="zigzag_atr_14_2",
    label="ZigZag ATR 14 × 2.0",
    description=(
        "Causal structural ZigZag. A candidate extreme becomes a confirmed swing only "
        "after price reverses by at least 2.0 times ATR14 measured at the candidate pivot."
    ),
    atr_period=ZIGZAG_ATR_PERIOD,
    reversal_atr=ZIGZAG_REVERSAL_ATR,
)
