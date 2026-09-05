export type IndicatorOperator = "gt" | "gte" | "lt" | "lte" | "eq" | "between";
export type PatternStatus = "forming" | "confirmed" | "failed" | "invalidated";
export type AnchorKind = "event" | "pattern_transition";
export type ConditionKind = "indicator" | "event" | "pattern_transition";
export type AnchorProvenanceFilter = "all" | "native_only" | "synthetic_only";

export type TimeRange = {
  from?: string;
  to?: string;
};

export type AnchorSpec = {
  kind: AnchorKind;
  event_type?: string;
  pattern_type?: string;
  status?: PatternStatus;
};

export type ConditionSpec = {
  kind: ConditionKind;
  indicator_key?: string;
  op?: IndicatorOperator;
  value?: number;
  min_value?: number;
  max_value?: number;
  event_type?: string;
  pattern_type?: string;
  status?: PatternStatus;
  within_previous_bars?: number;
  min_quality_score?: number;
};

export type ContextResolveRequest = {
  timeframe: string;
  range?: TimeRange;
  anchor: AnchorSpec;
  conditions: ConditionSpec[];
  max_occurrences: number;
};

export type SequenceStepSpec = {
  item: AnchorSpec;
  within_bars?: number;
};

export type SequenceResolveRequest = {
  timeframe: string;
  range?: TimeRange;
  steps: SequenceStepSpec[];
  final_conditions: ConditionSpec[];
  max_occurrences: number;
};

export type ForwardAnalysisRequest = {
  timeframe: string;
  context?: ContextResolveRequest;
  sequence?: SequenceResolveRequest;
  horizons: number[];
  first_hit_up_pct?: number;
  first_hit_down_pct?: number;
  persist_run: boolean;
  anchor_provenance_filter?: AnchorProvenanceFilter;
};

export type FirstHit = "up" | "down" | "none" | "ambiguous_same_candle";

export type HorizonOutcome = {
  horizon: number;
  complete: boolean;
  available_bars: number;
  incomplete_reason: "end_of_series" | "data_gap" | null;
  forward_return_pct: number | null;
  max_upside_pct: number | null;
  max_downside_pct: number | null;
  time_to_max_upside_bars: number | null;
  time_to_max_downside_bars: number | null;
  first_hit: FirstHit | null;
  first_hit_bars: number | null;
  future_contains_synthetic: boolean;
};

export type AnchorOutcome = {
  occurrence_key: string;
  anchor_time: string;
  reference_close: number;
  candle_provenance: string;
  horizons: HorizonOutcome[];
};

export type HorizonStatistics = {
  horizon: number;
  total_occurrences: number;
  complete_occurrences: number;
  incomplete_occurrences: number;
  positive_returns: number;
  zero_returns: number;
  negative_returns: number;
  mean_return_pct: number | null;
  median_return_pct: number | null;
  min_return_pct: number | null;
  max_return_pct: number | null;
  p25_return_pct: number | null;
  p75_return_pct: number | null;
  mean_max_upside_pct: number | null;
  median_max_upside_pct: number | null;
  mean_max_downside_pct: number | null;
  median_max_downside_pct: number | null;
  first_hit_counts: Record<string, number>;
};

export type ForwardAnalysisResponse = {
  run_key: string | null;
  symbol: string;
  timeframe: string;
  engine_version: string;
  query_kind: string;
  anchor_count: number;
  horizons: number[];
  statistics: HorizonStatistics[];
  occurrences: AnchorOutcome[];
};
