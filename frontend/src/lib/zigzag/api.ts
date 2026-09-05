import { appConfig } from "@/lib/config";
import type { ZigZagDefinition, ZigZagStatus, ZigZagSwing } from "@/lib/zigzag/types";

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(`${appConfig.apiBaseUrl}${path}`, {
    cache: "no-store",
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || `ZigZag API request failed with status ${response.status}`);
  }
  return (await response.json()) as T;
}

export function fetchZigZagRegistry(): Promise<ZigZagDefinition> {
  return getJson<ZigZagDefinition>("/zigzag/registry");
}

export function fetchZigZagStatus(timeframe: string): Promise<ZigZagStatus> {
  const query = new URLSearchParams({ timeframe });
  return getJson<ZigZagStatus>(`/zigzag/status?${query.toString()}`);
}

export function fetchZigZagSwings(params: {
  timeframe: string;
  from?: string;
  to?: string;
  confirmedBefore?: string;
  limit?: number;
}): Promise<ZigZagSwing[]> {
  const query = new URLSearchParams({
    timeframe: params.timeframe,
    limit: String(params.limit ?? 5000),
  });
  if (params.from) query.set("from", params.from);
  if (params.to) query.set("to", params.to);
  if (params.confirmedBefore) query.set("confirmed_before", params.confirmedBefore);
  return getJson<ZigZagSwing[]>(`/zigzag/swings?${query.toString()}`);
}
