from dataclasses import dataclass

PATTERN_REGISTRY_VERSION = "p5.v2"

# Pivot confirmation remains explicitly causal: a pivot at T is only known after
# PIVOT_RIGHT_BARS closed candles have elapsed.
PIVOT_LEFT_BARS = 3
PIVOT_RIGHT_BARS = 3
PIVOT_ATR_PERIOD = 14
PIVOT_MIN_PROMINENCE_ATR = 0.65
PIVOT_MIN_SEPARATION_BARS = 3

# Reversal-context rules. If there is not enough history, trend context is
# recorded as unknown instead of silently rejecting an otherwise valid shape.
PRIOR_TREND_LOOKBACK = 30
PRIOR_TREND_MIN_BARS = 8
PRIOR_TREND_MIN_DISPLACEMENT_ATR = 1.5

# Discrete reversal geometry.
DOUBLE_MIN_SPACING_BARS = 5
DOUBLE_MAX_SPACING_BARS = 120
DOUBLE_MAX_LEVEL_MISMATCH_ATR = 1.0
DOUBLE_MIN_DEPTH_ATR = 1.25
HS_MAX_SHOULDER_MISMATCH_ATR = 1.25
HS_MAX_NECKLINE_MISMATCH_ATR = 1.5
HS_MIN_HEAD_PROMINENCE_ATR = 1.0
HS_MIN_TIME_SYMMETRY = 0.35
HS_MAX_TIME_SYMMETRY = 2.85

# Trend-line geometry. Slopes are normalized by ATR per candle, which makes the
# same registry usable across 1m, 1h and 1d without hard-coded price percentages.
GEOMETRY_MIN_DURATION_BARS = 10
GEOMETRY_MAX_DURATION_BARS = 180
GEOMETRY_MAX_LINE_ERROR_ATR = 0.65
GEOMETRY_FLAT_SLOPE_ATR_PER_BAR = 0.035
GEOMETRY_PARALLEL_SLOPE_ATR_PER_BAR = 0.045
GEOMETRY_MIN_WIDTH_ATR = 1.5
GEOMETRY_MAX_CONVERGENCE_RATIO = 0.80
GEOMETRY_CHANNEL_MIN_WIDTH_RATIO = 0.65
GEOMETRY_CHANNEL_MAX_WIDTH_RATIO = 1.35
GEOMETRY_MAX_APEX_MULTIPLE = 4.0

# Lifecycle rules.
BREAKOUT_BUFFER_ATR = 0.10
MAX_LOOKAHEAD_MIN_BARS = 12
MAX_LOOKAHEAD_MAX_BARS = 90
POST_CONFIRM_INVALIDATION_MIN_BARS = 6
POST_CONFIRM_INVALIDATION_MAX_BARS = 30
OVERLAP_SUPPRESSION_RATIO = 0.72


@dataclass(frozen=True, slots=True)
class PatternDefinition:
    pattern_type: str
    label: str
    family: str
    description: str


PATTERNS: tuple[PatternDefinition, ...] = (
    PatternDefinition(
        "double_top",
        "Double top",
        "reversal",
        (
            "Deux sommets comparables après une tendance haussière, "
            "puis cassure du creux intermédiaire."
        ),
    ),
    PatternDefinition(
        "double_bottom",
        "Double bottom",
        "reversal",
        (
            "Deux creux comparables après une tendance baissière, "
            "puis cassure du sommet intermédiaire."
        ),
    ),
    PatternDefinition(
        "head_shoulders",
        "Head & shoulders",
        "reversal",
        "Trois sommets après une hausse, tête dominante et confirmation par cassure de neckline.",
    ),
    PatternDefinition(
        "inverse_head_shoulders",
        "Inverse H&S",
        "reversal",
        "Trois creux après une baisse, tête dominante et confirmation par cassure de neckline.",
    ),
    PatternDefinition(
        "ascending_triangle",
        "Triangle ascendant",
        "consolidation",
        "Résistance quasi plate, support ascendant, bornes convergentes et cassure future.",
    ),
    PatternDefinition(
        "descending_triangle",
        "Triangle descendant",
        "consolidation",
        "Support quasi plat, résistance descendante, bornes convergentes et cassure future.",
    ),
    PatternDefinition(
        "symmetrical_triangle",
        "Triangle symétrique",
        "consolidation",
        "Résistance descendante et support ascendant avec contraction mesurable.",
    ),
    PatternDefinition(
        "rising_wedge",
        "Rising wedge",
        "consolidation",
        "Deux bornes ascendantes convergentes, le support montant plus vite que la résistance.",
    ),
    PatternDefinition(
        "falling_wedge",
        "Falling wedge",
        "consolidation",
        "Deux bornes descendantes convergentes, la résistance baissant plus vite que le support.",
    ),
    PatternDefinition(
        "ascending_channel",
        "Canal ascendant",
        "channel",
        "Deux bornes ascendantes approximativement parallèles et de largeur stable.",
    ),
    PatternDefinition(
        "descending_channel",
        "Canal descendant",
        "channel",
        "Deux bornes descendantes approximativement parallèles et de largeur stable.",
    ),
    PatternDefinition(
        "range",
        "Range",
        "range",
        "Support et résistance approximativement horizontaux, suffisamment espacés et retestés.",
    ),
)

PATTERN_BY_TYPE = {item.pattern_type: item for item in PATTERNS}
