export type ZigZagDefinition = {
  key: string;
  label: string;
  description: string;
  atr_period: number;
  reversal_atr: number;
  registry_version: string;
};

export type ZigZagStatus = {
  source: string;
  symbol: string;
  timeframe: string;
  registry_version: string;
  atr_period: number;
  reversal_atr: number;
  swings: number;
  highs: number;
  lows: number;
  first_pivot_time: string | null;
  last_pivot_time: string | null;
  last_confirmed_at: string | null;
};

export type ZigZagSwingKind = "high" | "low";

export type ZigZagSwing = {
  kind: ZigZagSwingKind;
  pivot_time: string;
  confirmed_at: string;
  price: number;
  atr_at_pivot: number;
  reversal_threshold: number;
  amplitude_pct: number | null;
  amplitude_atr: number | null;
  bars_from_previous: number | null;
  candle_provenance: string;
  confirmation_candle_provenance: string;
};

export type ZigZagStructureLabel = "H" | "L" | "HH" | "LH" | "HL" | "LL";

export type LabeledZigZagSwing = ZigZagSwing & {
  structure_label: ZigZagStructureLabel;
};
