import { appConfig } from "@/lib/config";
import type {
  CalibrationCandidateFamily,
  CalibrationPivotSource,
  PatternCalibrationCandidate,
  PatternCalibrationRegistry,
  PatternCalibrationStatus,
  PatternCalibrationSummary,
} from "@/lib/pattern-calibration/types";

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(`${appConfig.apiBaseUrl}${path}`, {
    cache: "no-store",
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || `Pattern calibration API request failed with status ${response.status}`);
  }
  return (await response.json()) as T;
}

export function fetchPatternCalibrationRegistry(): Promise<PatternCalibrationRegistry> {
  return getJson<PatternCalibrationRegistry>("/pattern-calibration/registry");
}

export function fetchPatternCalibrationStatus(timeframe: string): Promise<PatternCalibrationStatus> {
  const query = new URLSearchParams({ timeframe });
  return getJson<PatternCalibrationStatus>(`/pattern-calibration/status?${query.toString()}`);
}

export function fetchPatternCalibrationSummary(timeframe: string): Promise<PatternCalibrationSummary> {
  const query = new URLSearchParams({ timeframe });
  return getJson<PatternCalibrationSummary>(`/pattern-calibration/summary?${query.toString()}`);
}

export function fetchPatternCalibrationCandidates(params: {
  timeframe: string;
  pivotSources?: CalibrationPivotSource[];
  patternTypes?: string[];
  candidateFamilies?: CalibrationCandidateFamily[];
  accepted?: boolean;
  limit?: number;
}): Promise<PatternCalibrationCandidate[]> {
  const query = new URLSearchParams({
    timeframe: params.timeframe,
    limit: String(params.limit ?? 20_000),
  });
  for (const source of params.pivotSources ?? []) query.append("pivot_sources", source);
  for (const patternType of params.patternTypes ?? []) query.append("pattern_types", patternType);
  for (const family of params.candidateFamilies ?? []) query.append("candidate_families", family);
  if (params.accepted != null) query.set("accepted", String(params.accepted));
  return getJson<PatternCalibrationCandidate[]>(`/pattern-calibration/candidates?${query.toString()}`);
}
