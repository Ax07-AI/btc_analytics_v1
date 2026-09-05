export type PatternDefinition = {
  pattern_type: string;
  label: string;
  family: string;
  description: string;
};

export type PatternPivot = {
  kind: "high" | "low";
  pivot_time: string;
  confirmed_at: string;
  price: number;
  candle_provenance: string;
};

export type ChartPatternStatus = "forming" | "confirmed" | "failed" | "invalidated";

export type ChartPattern = {
  pattern_key: string;
  pattern_type: string;
  label: string;
  family: string;
  direction: "up" | "down" | "neutral";
  status: ChartPatternStatus;
  start_time: string;
  detected_at: string;
  end_time: string;
  confirmed_at: string | null;
  failed_at: string | null;
  invalidated_at: string | null;
  breakout_level: number | null;
  candle_provenance: string;
  points: Array<{ kind?: string; time: string; confirmed_at?: string; price: number }>;
  segments: Array<{ name: string; time1: string; price1: number; time2: string; price2: number }>;
  metadata: Record<string, number | string | null>;
};

export type PatternTransition = {
  pattern_key: string;
  pattern_type: string;
  label: string;
  status: ChartPatternStatus;
  occurred_at: string;
  candle_provenance: string;
  payload: Record<string, number | string | null>;
};

export type PatternStatus = {
  source: string;
  symbol: string;
  timeframe: string;
  registry_version: string;
  pivots: number;
  patterns: number;
  forming: number;
  confirmed: number;
  failed: number;
  invalidated: number;
};
