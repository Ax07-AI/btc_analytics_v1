import { appConfig } from "@/lib/config";
import type {
  AnalysisStatus,
  EventDefinition,
  IndicatorDefinition,
  IndicatorSnapshot,
  TechnicalEvent,
} from "@/lib/analysis/types";

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(`${appConfig.apiBaseUrl}${path}`, {
    cache: "no-store",
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || `Analysis API request failed with status ${response.status}`);
  }
  return (await response.json()) as T;
}

export async function fetchIndicatorRegistry(): Promise<IndicatorDefinition[]> {
  return getJson<IndicatorDefinition[]>("/analysis/indicators/registry");
}

export async function fetchEventRegistry(): Promise<EventDefinition[]> {
  return getJson<EventDefinition[]>("/analysis/events/registry");
}

export async function fetchAnalysisStatus(timeframe: string): Promise<AnalysisStatus> {
  const params = new URLSearchParams({ timeframe });
  return getJson<AnalysisStatus>(`/analysis/status?${params.toString()}`);
}

export async function fetchIndicators(params: {
  timeframe: string;
  from?: string;
  to?: string;
  limit?: number;
}): Promise<IndicatorSnapshot[]> {
  const query = new URLSearchParams({
    timeframe: params.timeframe,
    limit: String(params.limit ?? 1200),
  });
  if (params.from) query.set("from", params.from);
  if (params.to) query.set("to", params.to);
  return getJson<IndicatorSnapshot[]>(`/analysis/indicators?${query.toString()}`);
}

export async function fetchEvents(params: {
  timeframe: string;
  from?: string;
  to?: string;
  limit?: number;
}): Promise<TechnicalEvent[]> {
  const query = new URLSearchParams({
    timeframe: params.timeframe,
    limit: String(params.limit ?? 5000),
  });
  if (params.from) query.set("from", params.from);
  if (params.to) query.set("to", params.to);
  return getJson<TechnicalEvent[]>(`/analysis/events?${query.toString()}`);
}
