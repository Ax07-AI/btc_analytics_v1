import type { ChartPattern, ChartPatternStatus } from "@/lib/patterns/types";

export const DEFAULT_PATTERN_STATUSES = new Set<ChartPatternStatus>(["confirmed"]);
export const DEFAULT_PATTERN_QUALITY = 70;
export const MAX_PATTERN_OVERLAYS = 6;
export const MAX_PATTERN_LIST_ITEMS = 24;

export const PATTERN_STATUS_LABELS: Record<ChartPatternStatus, string> = {
  forming: "Formation",
  confirmed: "Confirmé",
  failed: "Échec",
  invalidated: "Invalidé",
};

export const PATTERN_STATUS_COLORS: Record<ChartPatternStatus, string> = {
  forming: "#a1a1aa",
  confirmed: "#22c55e",
  failed: "#f97316",
  invalidated: "#ef4444",
};

export function patternQuality(pattern: ChartPattern): number {
  const raw = pattern.metadata.quality_score;
  const value = typeof raw === "number" ? raw : Number(raw);
  return Number.isFinite(value) ? Math.max(0, Math.min(100, value)) : 0;
}

export function patternPriorTrend(pattern: ChartPattern): string | null {
  const value = pattern.metadata.prior_trend;
  return typeof value === "string" && value.length > 0 ? value : null;
}

export function patternStatusLabel(status: ChartPatternStatus): string {
  return PATTERN_STATUS_LABELS[status];
}

const PATTERN_METRIC_LABELS: Record<string, string> = {
  level_mismatch_atr: "Écart niveaux (ATR)",
  depth_atr: "Profondeur (ATR)",
  prominence_atr: "Prominence (ATR)",
  high_line_error_atr: "Erreur borne haute (ATR)",
  low_line_error_atr: "Erreur borne basse (ATR)",
  width_ratio: "Ratio largeur",
  duration_bars: "Durée (bougies)",
  breakout_strength_atr: "Force breakout (ATR)",
  volume_ratio_20: "Ratio volume 20",
  neckline_slope_atr_per_bar: "Pente neckline (ATR/bar)",
  prior_trend_strength_atr: "Force tendance préalable (ATR)",
};

export function patternMetricEntries(pattern: ChartPattern): Array<[string, number | string]> {
  const entries: Array<[string, number | string]> = [];

  for (const [key, label] of Object.entries(PATTERN_METRIC_LABELS)) {
    const value = pattern.metadata[key];

    if (typeof value === "number" && Number.isFinite(value)) {
      entries.push([label, value]);
      continue;
    }

    if (typeof value === "string" && value.length > 0) {
      entries.push([label, value]);
    }
  }

  return entries;
}
