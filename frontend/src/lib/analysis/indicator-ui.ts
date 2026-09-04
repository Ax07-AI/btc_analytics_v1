export type IndicatorControlGroup =
  | "trend"
  | "momentum"
  | "volatility"
  | "strength"
  | "volume"
  | "structure";

export type ChartRenderKind = "line" | "histogram" | "raw-volume";

export type IndicatorUiConfig = {
  key: string;
  group: IndicatorControlGroup;
  pane: string;
  render: ChartRenderKind;
  color: string;
  lineWidth?: 1 | 2;
  defaultVisible?: boolean;
  histogramPositiveColor?: string;
  histogramNegativeColor?: string;
};

export const RAW_VOLUME_KEY = "__volume__";

export const INDICATOR_UI: readonly IndicatorUiConfig[] = [
  { key: "sma_20", group: "trend", pane: "price", render: "line", color: "#67e8f9" },
  { key: "sma_50", group: "trend", pane: "price", render: "line", color: "#c4b5fd" },
  { key: "sma_100", group: "trend", pane: "price", render: "line", color: "#f9a8d4" },
  { key: "sma_200", group: "trend", pane: "price", render: "line", color: "#fde68a" },
  { key: "ema_9", group: "trend", pane: "price", render: "line", color: "#2dd4bf", lineWidth: 2 },
  { key: "ema_20", group: "trend", pane: "price", render: "line", color: "#38bdf8", lineWidth: 2, defaultVisible: true },
  { key: "ema_50", group: "trend", pane: "price", render: "line", color: "#a78bfa", lineWidth: 2, defaultVisible: true },
  { key: "ema_100", group: "trend", pane: "price", render: "line", color: "#f472b6", lineWidth: 2 },
  { key: "ema_200", group: "trend", pane: "price", render: "line", color: "#f59e0b", lineWidth: 2, defaultVisible: true },

  { key: "rsi_14", group: "momentum", pane: "rsi", render: "line", color: "#22d3ee", lineWidth: 2 },
  { key: "stoch_rsi_k_14_14_3_3", group: "momentum", pane: "stoch-rsi", render: "line", color: "#60a5fa", lineWidth: 2 },
  { key: "stoch_rsi_d_14_14_3_3", group: "momentum", pane: "stoch-rsi", render: "line", color: "#f97316" },
  { key: "roc_12", group: "momentum", pane: "roc", render: "line", color: "#34d399", lineWidth: 2 },
  { key: "macd_12_26_9", group: "momentum", pane: "macd", render: "line", color: "#60a5fa", lineWidth: 2 },
  { key: "macd_signal_12_26_9", group: "momentum", pane: "macd", render: "line", color: "#f97316" },
  {
    key: "macd_hist_12_26_9",
    group: "momentum",
    pane: "macd",
    render: "histogram",
    color: "#71717a",
    histogramPositiveColor: "rgba(34, 197, 94, 0.55)",
    histogramNegativeColor: "rgba(239, 68, 68, 0.55)",
  },

  { key: "atr_14", group: "volatility", pane: "atr", render: "line", color: "#fb7185", lineWidth: 2 },
  { key: "bb_upper_20_2", group: "volatility", pane: "price", render: "line", color: "#71717a" },
  { key: "bb_mid_20_2", group: "volatility", pane: "price", render: "line", color: "#52525b" },
  { key: "bb_lower_20_2", group: "volatility", pane: "price", render: "line", color: "#71717a" },

  { key: "adx_14", group: "strength", pane: "adx", render: "line", color: "#facc15", lineWidth: 2 },
  { key: "plus_di_14", group: "strength", pane: "adx", render: "line", color: "#22c55e" },
  { key: "minus_di_14", group: "strength", pane: "adx", render: "line", color: "#ef4444" },

  { key: RAW_VOLUME_KEY, group: "volume", pane: "volume", render: "raw-volume", color: "#71717a", defaultVisible: true },
  { key: "volume_sma_20", group: "volume", pane: "volume", render: "line", color: "#facc15" },
  { key: "volume_ratio_20", group: "volume", pane: "volume-ratio", render: "line", color: "#a78bfa", lineWidth: 2 },
  { key: "obv", group: "volume", pane: "obv", render: "line", color: "#2dd4bf", lineWidth: 2 },
  { key: "mfi_14", group: "volume", pane: "mfi", render: "line", color: "#38bdf8", lineWidth: 2 },
  { key: "cmf_20", group: "volume", pane: "cmf", render: "line", color: "#34d399", lineWidth: 2 },
  { key: "rolling_vwap_20", group: "volume", pane: "price", render: "line", color: "#e879f9", lineWidth: 2 },

  { key: "donchian_upper_20", group: "structure", pane: "price", render: "line", color: "#14b8a6" },
  { key: "donchian_lower_20", group: "structure", pane: "price", render: "line", color: "#14b8a6" },
  { key: "rolling_high_prev_20", group: "structure", pane: "price", render: "line", color: "#84cc16" },
  { key: "rolling_low_prev_20", group: "structure", pane: "price", render: "line", color: "#84cc16" },
  { key: "rolling_high_prev_50", group: "structure", pane: "price", render: "line", color: "#22c55e" },
  { key: "rolling_low_prev_50", group: "structure", pane: "price", render: "line", color: "#22c55e" },
  { key: "rolling_high_prev_100", group: "structure", pane: "price", render: "line", color: "#16a34a" },
  { key: "rolling_low_prev_100", group: "structure", pane: "price", render: "line", color: "#16a34a" },
] as const;

export const INDICATOR_UI_BY_KEY = new Map(INDICATOR_UI.map((item) => [item.key, item]));

export const DEFAULT_ENABLED_SERIES = new Set(
  INDICATOR_UI.filter((item) => item.defaultVisible).map((item) => item.key),
);

export const CONTROL_GROUPS: readonly {
  id: IndicatorControlGroup;
  label: string;
  description: string;
}[] = [
  { id: "trend", label: "Tendance", description: "SMA, EMA et structure directionnelle du prix." },
  { id: "momentum", label: "Momentum", description: "RSI, Stoch RSI, ROC et MACD." },
  { id: "volatility", label: "Volatilité", description: "ATR et bandes de Bollinger." },
  { id: "strength", label: "Force", description: "ADX et DMI (+DI / -DI)." },
  { id: "volume", label: "Volume", description: "Volume, moyenne, ratio, OBV, MFI, CMF et VWAP." },
  { id: "structure", label: "Structure", description: "Donchian et niveaux high/low précédents." },
] as const;

export const FALLBACK_LABELS: Record<string, string> = {
  [RAW_VOLUME_KEY]: "Volume",
};

export const METRIC_GROUPS: readonly {
  label: string;
  metrics: readonly { key: string; label: string; digits?: number }[];
}[] = [
  {
    label: "Momentum / force",
    metrics: [
      { key: "rsi_14", label: "RSI 14" },
      { key: "rsi_delta_14", label: "RSI Δ" },
      { key: "roc_12", label: "ROC 12 %" },
      { key: "adx_14", label: "ADX 14" },
      { key: "mfi_14", label: "MFI 14" },
      { key: "cmf_20", label: "CMF 20", digits: 3 },
    ],
  },
  {
    label: "Volatilité / position",
    metrics: [
      { key: "atr_14", label: "ATR 14" },
      { key: "atr_pct_14", label: "ATR %" },
      { key: "bb_width_pct_20_2", label: "BB width %" },
      { key: "bb_position_20_2", label: "BB position", digits: 3 },
      { key: "donchian_position_20", label: "Donchian pos.", digits: 3 },
      { key: "volume_ratio_20", label: "Volume ratio" },
    ],
  },
  {
    label: "Distances / slopes",
    metrics: [
      { key: "ema_20_distance_pct", label: "Dist. EMA20 %" },
      { key: "ema_50_distance_pct", label: "Dist. EMA50 %" },
      { key: "ema_200_distance_pct", label: "Dist. EMA200 %" },
      { key: "ema_20_slope_pct", label: "Slope EMA20 %", digits: 3 },
      { key: "ema_50_slope_pct", label: "Slope EMA50 %", digits: 3 },
      { key: "ema_200_slope_pct", label: "Slope EMA200 %", digits: 3 },
      { key: "distance_to_high_20_pct", label: "Dist. high20 %" },
      { key: "distance_to_low_20_pct", label: "Dist. low20 %" },
    ],
  },
] as const;

type EventRequirement = {
  allOf?: readonly string[];
  anyOf?: readonly string[];
};

export const EVENT_REQUIREMENTS: Record<string, EventRequirement> = {
  ema_9_cross_20_up: { allOf: ["ema_9", "ema_20"] },
  ema_9_cross_20_down: { allOf: ["ema_9", "ema_20"] },
  ema_20_cross_50_up: { allOf: ["ema_20", "ema_50"] },
  ema_20_cross_50_down: { allOf: ["ema_20", "ema_50"] },
  ema_50_cross_200_up: { allOf: ["ema_50", "ema_200"] },
  ema_50_cross_200_down: { allOf: ["ema_50", "ema_200"] },
  price_cross_ema_200_up: { allOf: ["ema_200"] },
  price_cross_ema_200_down: { allOf: ["ema_200"] },
  rsi_enter_oversold: { allOf: ["rsi_14"] },
  rsi_exit_oversold: { allOf: ["rsi_14"] },
  rsi_cross_50_up: { allOf: ["rsi_14"] },
  rsi_cross_50_down: { allOf: ["rsi_14"] },
  rsi_enter_overbought: { allOf: ["rsi_14"] },
  rsi_exit_overbought: { allOf: ["rsi_14"] },
  macd_cross_up: { allOf: ["macd_12_26_9", "macd_signal_12_26_9"] },
  macd_cross_down: { allOf: ["macd_12_26_9", "macd_signal_12_26_9"] },
  macd_hist_zero_up: { allOf: ["macd_hist_12_26_9"] },
  macd_hist_zero_down: { allOf: ["macd_hist_12_26_9"] },
  roc_zero_up: { allOf: ["roc_12"] },
  roc_zero_down: { allOf: ["roc_12"] },
  adx_cross_25_up: { allOf: ["adx_14"] },
  adx_cross_25_down: { allOf: ["adx_14"] },
  dmi_cross_up: { allOf: ["plus_di_14", "minus_di_14"] },
  dmi_cross_down: { allOf: ["plus_di_14", "minus_di_14"] },
  bollinger_upper_break: { allOf: ["bb_upper_20_2"] },
  bollinger_lower_break: { allOf: ["bb_lower_20_2"] },
  donchian_high_break: { allOf: ["donchian_upper_20"] },
  donchian_low_break: { allOf: ["donchian_lower_20"] },
  volume_spike_20: { anyOf: [RAW_VOLUME_KEY, "volume_sma_20", "volume_ratio_20"] },
  mfi_enter_oversold: { allOf: ["mfi_14"] },
  mfi_exit_oversold: { allOf: ["mfi_14"] },
  mfi_enter_overbought: { allOf: ["mfi_14"] },
  mfi_exit_overbought: { allOf: ["mfi_14"] },
};

export function eventIsAvailable(eventType: string, enabledSeries: ReadonlySet<string>): boolean {
  const requirement = EVENT_REQUIREMENTS[eventType];
  if (!requirement) return false;
  if (requirement.allOf && !requirement.allOf.every((key) => enabledSeries.has(key))) return false;
  if (requirement.anyOf && !requirement.anyOf.some((key) => enabledSeries.has(key))) return false;
  return true;
}

export function activePaneIds(enabledSeries: ReadonlySet<string>): string[] {
  const panes = new Set<string>();
  for (const key of enabledSeries) {
    const config = INDICATOR_UI_BY_KEY.get(key);
    if (config && config.pane !== "price") panes.add(config.pane);
  }
  return [...panes];
}

export const PANE_ORDER = [
  "rsi",
  "stoch-rsi",
  "roc",
  "macd",
  "atr",
  "adx",
  "volume",
  "volume-ratio",
  "obv",
  "mfi",
  "cmf",
] as const;
