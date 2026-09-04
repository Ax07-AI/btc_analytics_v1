import { appConfig } from "@/lib/config";
import type {
  CandleProvenance,
  MarketCandle,
  MarketCoverage
} from "@/lib/market/types";

class MarketApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
  ) {
    super(message);
    this.name = "MarketApiError";
  }
}

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(`${appConfig.apiBaseUrl}${path}`, {
    cache: "no-store",
    headers: { Accept: "application/json" },
  });

  if (!response.ok) {
    const body = await response.text();
    throw new MarketApiError(
      body || `Market API request failed with status ${response.status}`,
      response.status,
    );
  }

  return (await response.json()) as T;
}

export async function fetchMarketCoverage(): Promise<MarketCoverage[]> {
  return getJson<MarketCoverage[]>("/market/timeframes");
}

export type FetchCandlesParams = {
  timeframe: string;
  from?: string;
  to?: string;
  limit?: number;
  closedOnly?: boolean;
  provenance?: CandleProvenance;
};

export async function fetchCandles({
  timeframe,
  from,
  to,
  limit = 1200,
  closedOnly = true,
  provenance,
}: FetchCandlesParams): Promise<MarketCandle[]> {
  const params = new URLSearchParams({
    timeframe,
    limit: String(limit),
    closed_only: String(closedOnly),
  });

  if (from) params.set("from", from);
  if (to) params.set("to", to);
  if (provenance) params.set("provenance", provenance);

  return getJson<MarketCandle[]>(`/market/candles?${params.toString()}`);
}


export { MarketApiError };
