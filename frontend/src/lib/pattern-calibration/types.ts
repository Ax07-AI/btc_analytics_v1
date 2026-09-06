export type CalibrationPivotSource = "p5_pivots" | "zigzag_p7c";
export type CalibrationCandidateFamily = "double" | "head_shoulders" | "geometry";

export type PatternCalibrationRegistry = {
  version: string;
  description: string;
  pivot_sources: CalibrationPivotSource[];
};

export type PatternCalibrationStatus = {
  source: string;
  symbol: string;
  timeframe: string;
  calibration_version: string;
  pattern_registry_version: string;
  zigzag_registry_version: string;
  p5_candidates: number;
  p5_accepted: number;
  zigzag_candidates: number;
  zigzag_accepted: number;
  created_at: string;
};

export type PatternCalibrationPoint = {
  kind: "high" | "low" | string;
  time: string;
  price: number;
  confirmed_at?: string;
};

export type PatternCalibrationMetric = number | string | boolean | null;

export type PatternCalibrationCandidate = {
  candidate_key: string;
  pivot_source: CalibrationPivotSource;
  candidate_family: CalibrationCandidateFamily;
  pattern_type: string;
  accepted: boolean;
  pattern_key: string | null;
  status: string;
  start_time: string;
  end_time: string;
  detected_at: string;
  rejection_reasons: string[];
  primary_rejection_reason: string | null;
  diagnostic_flags: string[];
  metrics: Record<string, PatternCalibrationMetric>;
  points: PatternCalibrationPoint[];
};

export type PatternCalibrationSummaryEntry = {
  pivot_source: CalibrationPivotSource;
  pattern_type: string;
  candidates: number;
  accepted: number;
  rejected: number;
  acceptance_rate: number;
  rejection_reasons: Record<string, number>;
};

export type PatternCalibrationSummary = {
  symbol: string;
  timeframe: string;
  calibration_version: string;
  entries: PatternCalibrationSummaryEntry[];
};
