const TIMEFRAME_MS: Record<string, number> = {
  "1m": 60_000,
  "3m": 3 * 60_000,
  "5m": 5 * 60_000,
  "15m": 15 * 60_000,
  "30m": 30 * 60_000,
  "1h": 60 * 60_000,
  "2h": 2 * 60 * 60_000,
  "4h": 4 * 60 * 60_000,
  "6h": 6 * 60 * 60_000,
  "8h": 8 * 60 * 60_000,
  "12h": 12 * 60 * 60_000,
  "1d": 24 * 60 * 60_000,
  "3d": 3 * 24 * 60 * 60_000,
  "1w": 7 * 24 * 60 * 60_000,
};

export function timeframeToMs(timeframe: string): number {
  const value = TIMEFRAME_MS[timeframe];
  if (!value) {
    throw new Error(`Unsupported frontend timeframe: ${timeframe}`);
  }
  return value;
}

export function clampIso(value: number, minimumIso: string | null): string {
  const minimum = minimumIso ? Date.parse(minimumIso) : Number.NEGATIVE_INFINITY;
  return new Date(Math.max(value, minimum)).toISOString();
}
