import { appConfig } from "@/lib/config";
import type {
  ChartPattern,
  PatternDefinition,
  PatternPivot,
  PatternStatus,
  PatternTransition,
} from "@/lib/patterns/types";

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(`${appConfig.apiBaseUrl}${path}`, {
    cache: "no-store",
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || `Patterns API request failed with status ${response.status}`);
  }
  return (await response.json()) as T;
}

export function fetchPatternRegistry(): Promise<PatternDefinition[]> {
  return getJson<PatternDefinition[]>("/patterns/registry");
}

export function fetchPatternStatus(timeframe: string): Promise<PatternStatus> {
  const query = new URLSearchParams({ timeframe });
  return getJson<PatternStatus>(`/patterns/status?${query.toString()}`);
}

function rangeQuery(params: { timeframe: string; from?: string; to?: string; limit?: number }) {
  const query = new URLSearchParams({ timeframe: params.timeframe, limit: String(params.limit ?? 5000) });
  if (params.from) query.set("from", params.from);
  if (params.to) query.set("to", params.to);
  return query;
}

export function fetchPatternPivots(params: { timeframe: string; from?: string; to?: string; limit?: number }): Promise<PatternPivot[]> {
  return getJson<PatternPivot[]>(`/patterns/pivots?${rangeQuery(params).toString()}`);
}

export function fetchPatterns(params: { timeframe: string; from?: string; to?: string; limit?: number }): Promise<ChartPattern[]> {
  return getJson<ChartPattern[]>(`/patterns?${rangeQuery(params).toString()}`);
}

export function fetchPatternTransitions(params: { timeframe: string; from?: string; to?: string; limit?: number }): Promise<PatternTransition[]> {
  return getJson<PatternTransition[]>(`/patterns/transitions?${rangeQuery(params).toString()}`);
}
