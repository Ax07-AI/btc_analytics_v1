from dataclasses import dataclass
from typing import Literal

from app.events.domain import EventDirection

EventMarkerPosition = Literal["aboveBar", "belowBar", "inBar"]
EventMarkerShape = Literal["arrowUp", "arrowDown", "circle", "square"]

EVENT_REGISTRY_VERSION = "p4.v1"


@dataclass(frozen=True, slots=True)
class EventDefinition:
    event_type: str
    label: str
    family: str
    direction: EventDirection
    marker_position: EventMarkerPosition
    marker_shape: EventMarkerShape
    marker_text: str


def _event(
    event_type: str,
    label: str,
    family: str,
    direction: EventDirection,
    marker_text: str,
) -> EventDefinition:
    return EventDefinition(
        event_type=event_type,
        label=label,
        family=family,
        direction=direction,
        marker_position=(
            "belowBar" if direction == "up" else "aboveBar" if direction == "down" else "inBar"
        ),
        marker_shape=(
            "arrowUp" if direction == "up" else "arrowDown" if direction == "down" else "circle"
        ),
        marker_text=marker_text,
    )


EVENTS: tuple[EventDefinition, ...] = (
    _event("ema_9_cross_20_up", "EMA 9 croise EMA 20 à la hausse", "trend", "up", "9/20↑"),
    _event("ema_9_cross_20_down", "EMA 9 croise EMA 20 à la baisse", "trend", "down", "9/20↓"),
    _event("ema_20_cross_50_up", "EMA 20 croise EMA 50 à la hausse", "trend", "up", "20/50↑"),
    _event("ema_20_cross_50_down", "EMA 20 croise EMA 50 à la baisse", "trend", "down", "20/50↓"),
    _event("ema_50_cross_200_up", "EMA 50 croise EMA 200 à la hausse", "trend", "up", "50/200↑"),
    _event(
        "ema_50_cross_200_down", "EMA 50 croise EMA 200 à la baisse", "trend", "down", "50/200↓"
    ),
    _event("price_cross_ema_200_up", "Prix croise EMA 200 à la hausse", "trend", "up", "P/200↑"),
    _event(
        "price_cross_ema_200_down", "Prix croise EMA 200 à la baisse", "trend", "down", "P/200↓"
    ),
    _event("rsi_enter_oversold", "RSI entre sous 30", "momentum", "down", "RSI<30"),
    _event("rsi_exit_oversold", "RSI repasse au-dessus de 30", "momentum", "up", "RSI>30"),
    _event("rsi_cross_50_up", "RSI croise 50 à la hausse", "momentum", "up", "RSI50↑"),
    _event("rsi_cross_50_down", "RSI croise 50 à la baisse", "momentum", "down", "RSI50↓"),
    _event("rsi_enter_overbought", "RSI entre au-dessus de 70", "momentum", "up", "RSI>70"),
    _event("rsi_exit_overbought", "RSI repasse sous 70", "momentum", "down", "RSI<70"),
    _event("macd_cross_up", "MACD croise son signal à la hausse", "momentum", "up", "MACD↑"),
    _event("macd_cross_down", "MACD croise son signal à la baisse", "momentum", "down", "MACD↓"),
    _event("macd_hist_zero_up", "Histogramme MACD passe positif", "momentum", "up", "HIST↑"),
    _event("macd_hist_zero_down", "Histogramme MACD passe négatif", "momentum", "down", "HIST↓"),
    _event("roc_zero_up", "ROC 12 passe positif", "momentum", "up", "ROC↑"),
    _event("roc_zero_down", "ROC 12 passe négatif", "momentum", "down", "ROC↓"),
    _event("adx_cross_25_up", "ADX croise 25 à la hausse", "strength", "up", "ADX>25"),
    _event("adx_cross_25_down", "ADX repasse sous 25", "strength", "down", "ADX<25"),
    _event("dmi_cross_up", "+DI croise -DI à la hausse", "strength", "up", "DMI↑"),
    _event("dmi_cross_down", "+DI croise -DI à la baisse", "strength", "down", "DMI↓"),
    _event(
        "bollinger_upper_break",
        "Clôture franchit la bande de Bollinger haute",
        "volatility",
        "up",
        "BB↑",
    ),
    _event(
        "bollinger_lower_break",
        "Clôture franchit la bande de Bollinger basse",
        "volatility",
        "down",
        "BB↓",
    ),
    _event(
        "donchian_high_break",
        "Plus haut franchit le Donchian 20 précédent",
        "structure",
        "up",
        "DC20↑",
    ),
    _event(
        "donchian_low_break",
        "Plus bas franchit le Donchian 20 précédent",
        "structure",
        "down",
        "DC20↓",
    ),
    _event("volume_spike_20", "Volume dépasse 1,5× sa SMA20", "volume", "neutral", "VOL×1.5"),
    _event("mfi_enter_oversold", "MFI entre sous 20", "volume", "down", "MFI<20"),
    _event("mfi_exit_oversold", "MFI repasse au-dessus de 20", "volume", "up", "MFI>20"),
    _event("mfi_enter_overbought", "MFI entre au-dessus de 80", "volume", "up", "MFI>80"),
    _event("mfi_exit_overbought", "MFI repasse sous 80", "volume", "down", "MFI<80"),
)

EVENT_BY_TYPE = {item.event_type: item for item in EVENTS}
