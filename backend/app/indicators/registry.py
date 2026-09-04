from dataclasses import dataclass
from typing import Literal

IndicatorFamily = Literal[
    "trend", "momentum", "volatility", "strength", "volume", "structure", "derived"
]
IndicatorDisplay = Literal["price", "oscillator", "histogram", "metric"]

REGISTRY_VERSION = "p4.v1"


@dataclass(frozen=True, slots=True)
class IndicatorDefinition:
    key: str
    label: str
    family: IndicatorFamily
    display: IndicatorDisplay
    description: str
    default_visible: bool = False


def _definition(
    key: str,
    label: str,
    family: IndicatorFamily,
    display: IndicatorDisplay,
    description: str,
    *,
    default_visible: bool = False,
) -> IndicatorDefinition:
    return IndicatorDefinition(
        key=key,
        label=label,
        family=family,
        display=display,
        description=description,
        default_visible=default_visible,
    )


INDICATORS: tuple[IndicatorDefinition, ...] = (
    *(
        _definition(
            f"sma_{period}",
            f"SMA {period}",
            "trend",
            "price",
            f"Simple moving average over {period} closed candles.",
        )
        for period in (20, 50, 100, 200)
    ),
    *(
        _definition(
            f"ema_{period}",
            f"EMA {period}",
            "trend",
            "price",
            f"EMA over {period} closed candles, seeded from the first SMA.",
            default_visible=period in (20, 50, 200),
        )
        for period in (9, 20, 50, 100, 200)
    ),
    _definition(
        "rsi_14", "RSI 14", "momentum", "oscillator", "Wilder RSI over 14 close changes."
    ),
    _definition(
        "rsi_delta_14", "RSI Δ", "derived", "metric", "One-candle change in RSI 14."
    ),
    _definition(
        "stoch_rsi_k_14_14_3_3",
        "Stoch RSI %K",
        "momentum",
        "oscillator",
        "Stochastic RSI 14/14 with 3-period K smoothing.",
    ),
    _definition(
        "stoch_rsi_d_14_14_3_3",
        "Stoch RSI %D",
        "momentum",
        "oscillator",
        "Three-period smoothing of Stoch RSI K.",
    ),
    _definition("roc_12", "ROC 12", "momentum", "oscillator", "Twelve-candle ROC in percent."),
    _definition("macd_12_26_9", "MACD", "momentum", "oscillator", "EMA12 minus EMA26."),
    _definition(
        "macd_signal_12_26_9",
        "MACD signal",
        "momentum",
        "oscillator",
        "Nine-value EMA of MACD.",
    ),
    _definition(
        "macd_hist_12_26_9",
        "MACD histogram",
        "momentum",
        "histogram",
        "MACD minus its signal line.",
    ),
    _definition(
        "atr_14", "ATR 14", "volatility", "metric", "Wilder average true range over 14 candles."
    ),
    _definition(
        "atr_pct_14", "ATR 14 %", "derived", "metric", "ATR 14 as a percentage of close."
    ),
    _definition(
        "bb_mid_20_2",
        "BB mid",
        "volatility",
        "price",
        "Twenty-candle SMA used by Bollinger Bands.",
    ),
    _definition(
        "bb_upper_20_2",
        "BB upper",
        "volatility",
        "price",
        "SMA20 plus two population standard deviations.",
    ),
    _definition(
        "bb_lower_20_2",
        "BB lower",
        "volatility",
        "price",
        "SMA20 minus two population standard deviations.",
    ),
    _definition(
        "bb_width_pct_20_2",
        "BB width %",
        "derived",
        "metric",
        "Bollinger band width as percent of middle band.",
    ),
    _definition(
        "bb_position_20_2",
        "BB position",
        "derived",
        "oscillator",
        "Close position between lower and upper Bollinger bands.",
    ),
    _definition("adx_14", "ADX 14", "strength", "oscillator", "Wilder ADX."),
    _definition("plus_di_14", "+DI 14", "strength", "oscillator", "Positive DI."),
    _definition("minus_di_14", "-DI 14", "strength", "oscillator", "Negative DI."),
    _definition(
        "volume_sma_20",
        "Volume SMA 20",
        "volume",
        "histogram",
        "Twenty-candle simple moving average of base volume.",
    ),
    _definition(
        "volume_ratio_20",
        "Volume ratio 20",
        "derived",
        "metric",
        "Current volume divided by Volume SMA20.",
    ),
    _definition("obv", "OBV", "volume", "metric", "On-balance volume."),
    _definition("mfi_14", "MFI 14", "volume", "oscillator", "Money Flow Index over 14 candles."),
    _definition("cmf_20", "CMF 20", "volume", "oscillator", "Chaikin Money Flow over 20 candles."),
    _definition(
        "rolling_vwap_20",
        "Rolling VWAP 20",
        "volume",
        "price",
        "Twenty-candle VWAP using typical price and base volume.",
    ),
    _definition(
        "donchian_upper_20",
        "Donchian upper 20",
        "structure",
        "price",
        "Highest high of the previous 20 closed candles; current excluded.",
    ),
    _definition(
        "donchian_lower_20",
        "Donchian lower 20",
        "structure",
        "price",
        "Lowest low of the previous 20 closed candles; current excluded.",
    ),
    _definition(
        "donchian_position_20",
        "Donchian position",
        "derived",
        "oscillator",
        "Close position inside the previous 20-candle Donchian range.",
    ),
    *(
        _definition(
            f"rolling_high_prev_{period}",
            f"Previous high {period}",
            "structure",
            "price",
            f"Highest high of previous {period} candles; current excluded.",
        )
        for period in (20, 50, 100)
    ),
    *(
        _definition(
            f"rolling_low_prev_{period}",
            f"Previous low {period}",
            "structure",
            "price",
            f"Lowest low of previous {period} candles; current excluded.",
        )
        for period in (20, 50, 100)
    ),
    _definition(
        "distance_to_high_20_pct",
        "Distance high 20 %",
        "derived",
        "metric",
        "Close distance to previous 20-candle high in percent.",
    ),
    _definition(
        "distance_to_low_20_pct",
        "Distance low 20 %",
        "derived",
        "metric",
        "Close distance to previous 20-candle low in percent.",
    ),
    *(
        _definition(
            f"ema_{period}_distance_pct",
            f"Distance EMA {period} %",
            "derived",
            "metric",
            f"Close distance to EMA {period} in percent.",
        )
        for period in (20, 50, 200)
    ),
    *(
        _definition(
            f"ema_{period}_slope_pct",
            f"Slope EMA {period} %",
            "derived",
            "metric",
            f"One-candle percentage change of EMA {period}.",
        )
        for period in (20, 50, 200)
    ),
)

INDICATOR_BY_KEY = {item.key: item for item in INDICATORS}
INDICATOR_KEYS = tuple(INDICATOR_BY_KEY)
