export type IndicatorDefinition = {
  key: string;
  label: string;
  family: string;
  display: string;
  description: string;
  default_visible: boolean;
};

export type EventDefinition = {
  event_type: string;
  label: string;
  family: string;
  direction: "up" | "down" | "neutral";
  marker_position: "aboveBar" | "belowBar" | "inBar";
  marker_shape: "arrowUp" | "arrowDown" | "circle" | "square";
  marker_text: string;
};

export type IndicatorSnapshot = {
  source: string;
  symbol: string;
  timeframe: string;
  open_time: string;
  registry_version: string;
  candle_provenance: string;
  values: Record<string, number | null>;
};

export type TechnicalEvent = {
  source: string;
  symbol: string;
  timeframe: string;
  open_time: string;
  registry_version: string;
  event_type: string;
  label: string;
  family: string;
  direction: "up" | "down" | "neutral";
  candle_provenance: string;
  marker_position: "aboveBar" | "belowBar" | "inBar";
  marker_shape: "arrowUp" | "arrowDown" | "circle" | "square";
  marker_text: string;
  payload: Record<string, number | string | null>;
};

export type AnalysisStatus = {
  source: string;
  symbol: string;
  timeframe: string;
  registry_version: string;
  indicator_snapshots: number;
  events: number;
};
