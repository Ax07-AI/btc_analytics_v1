"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { ForwardAnalysisPanel } from "@/components/analysis/ForwardAnalysisPanel";
import { TradingViewChart } from "@/components/market/TradingViewChart";
import {
  fetchAnalysisStatus,
  fetchEventRegistry,
  fetchEvents,
  fetchIndicatorRegistry,
  fetchIndicators,
} from "@/lib/analysis/api";
import {
  CONTROL_GROUPS,
  DEFAULT_ENABLED_SERIES,
  EVENT_REQUIREMENTS,
  FALLBACK_LABELS,
  INDICATOR_UI,
  METRIC_GROUPS,
  eventIsAvailable,
  type IndicatorControlGroup,
} from "@/lib/analysis/indicator-ui";
import type {
  AnalysisStatus,
  EventDefinition,
  IndicatorDefinition,
  IndicatorSnapshot,
  TechnicalEvent,
} from "@/lib/analysis/types";
import { appConfig } from "@/lib/config";
import { fetchCandles, fetchMarketCoverage } from "@/lib/market/api";
import { clampIso, timeframeToMs } from "@/lib/market/timeframes";
import type { MarketCandle, MarketCoverage } from "@/lib/market/types";
import {
  fetchPatternPivots,
  fetchPatternRegistry,
  fetchPatterns,
  fetchPatternStatus,
  fetchPatternTransitions,
} from "@/lib/patterns/api";
import {
  DEFAULT_PATTERN_QUALITY,
  DEFAULT_PATTERN_STATUSES,
  MAX_PATTERN_LIST_ITEMS,
  MAX_PATTERN_OVERLAYS,
  PATTERN_STATUS_LABELS,
  patternMetricEntries,
  patternPriorTrend,
  patternQuality,
} from "@/lib/patterns/pattern-ui";
import type {
  ChartPattern,
  ChartPatternStatus,
  PatternDefinition,
  PatternPivot,
  PatternStatus,
  PatternTransition,
} from "@/lib/patterns/types";

const INITIAL_BARS = 1200;
const HISTORY_BATCH = 1200;

type MarketWindow = {
  candles: MarketCandle[];
  indicators: IndicatorSnapshot[];
  events: TechnicalEvent[];
  patterns: ChartPattern[];
  pivots: PatternPivot[];
  patternTransitions: PatternTransition[];
};

function mergeByTime<T extends { open_time: string }>(current: T[], incoming: T[]): T[] {
  const byOpenTime = new Map<string, T>();
  for (const item of current) byOpenTime.set(item.open_time, item);
  for (const item of incoming) byOpenTime.set(item.open_time, item);
  return [...byOpenTime.values()].sort(
    (a, b) => Date.parse(a.open_time) - Date.parse(b.open_time),
  );
}

function mergeEvents(current: TechnicalEvent[], incoming: TechnicalEvent[]): TechnicalEvent[] {
  const byIdentity = new Map<string, TechnicalEvent>();
  for (const event of [...current, ...incoming]) {
    byIdentity.set(`${event.open_time}:${event.event_type}`, event);
  }
  return [...byIdentity.values()].sort(
    (a, b) => Date.parse(a.open_time) - Date.parse(b.open_time),
  );
}

function mergePivots(current: PatternPivot[], incoming: PatternPivot[]): PatternPivot[] {
  const byIdentity = new Map<string, PatternPivot>();
  for (const pivot of [...current, ...incoming]) {
    byIdentity.set(`${pivot.pivot_time}:${pivot.kind}`, pivot);
  }
  return [...byIdentity.values()].sort(
    (a, b) => Date.parse(a.pivot_time) - Date.parse(b.pivot_time),
  );
}

function mergePatternTransitions(
  current: PatternTransition[],
  incoming: PatternTransition[],
): PatternTransition[] {
  const byIdentity = new Map<string, PatternTransition>();
  for (const transition of [...current, ...incoming]) {
    const key = `${transition.pattern_key}:${transition.status}:${transition.occurred_at}`;
    byIdentity.set(key, transition);
  }
  return [...byIdentity.values()].sort(
    (a, b) => Date.parse(a.occurred_at) - Date.parse(b.occurred_at),
  );
}

function preferredCoverage(coverages: MarketCoverage[]): MarketCoverage | null {
  const populated = coverages.filter((coverage) => coverage.closed_candle_count > 0);
  if (populated.length === 0) return coverages[0] ?? null;

  const preferred = ["1h", "4h", "1d", "15m", "5m", "1m"];
  for (const timeframe of preferred) {
    const match = populated.find((coverage) => coverage.timeframe === timeframe);
    if (match) return match;
  }
  return populated[0] ?? null;
}

function formatPrice(value: string | undefined): string {
  if (!value) return "—";
  const number = Number(value);
  if (!Number.isFinite(number)) return value;
  return new Intl.NumberFormat("fr-FR", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(number);
}

function formatNumber(value: number | null | undefined, digits = 2): string {
  if (value == null || !Number.isFinite(value)) return "—";
  return new Intl.NumberFormat("fr-FR", {
    maximumFractionDigits: digits,
  }).format(value);
}

function formatCompact(value: string | number | undefined): string {
  const number = Number(value);
  if (!Number.isFinite(number)) return "—";
  return new Intl.NumberFormat("fr-FR", {
    notation: "compact",
    maximumFractionDigits: 2,
  }).format(number);
}

function formatDate(value: string | null | undefined): string {
  if (!value) return "—";
  return new Intl.DateTimeFormat("fr-FR", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "UTC",
  }).format(new Date(value));
}

function seriesForGroup(group: IndicatorControlGroup) {
  return INDICATOR_UI.filter((item) => item.group === group);
}

export function MarketWorkspace() {
  const [coverages, setCoverages] = useState<MarketCoverage[]>([]);
  const [timeframe, setTimeframe] = useState<string | null>(null);
  const [candles, setCandles] = useState<MarketCandle[]>([]);
  const [indicators, setIndicators] = useState<IndicatorSnapshot[]>([]);
  const [events, setEvents] = useState<TechnicalEvent[]>([]);
  const [indicatorRegistry, setIndicatorRegistry] = useState<IndicatorDefinition[]>([]);
  const [eventRegistry, setEventRegistry] = useState<EventDefinition[]>([]);
  const [analysisStatus, setAnalysisStatus] = useState<AnalysisStatus | null>(null);
  const [patternRegistry, setPatternRegistry] = useState<PatternDefinition[]>([]);
  const [patternStatus, setPatternStatus] = useState<PatternStatus | null>(null);
  const [patterns, setPatterns] = useState<ChartPattern[]>([]);
  const [pivots, setPivots] = useState<PatternPivot[]>([]);
  const [patternTransitions, setPatternTransitions] = useState<PatternTransition[]>([]);
  const [showPatterns, setShowPatterns] = useState(true);
  const [showPatternMarkers, setShowPatternMarkers] = useState(true);
  const [showPivots, setShowPivots] = useState(false);
  const [enabledPatternTypes, setEnabledPatternTypes] = useState<Set<string>>(() => new Set());
  const [enabledPatternStatuses, setEnabledPatternStatuses] = useState<Set<ChartPatternStatus>>(() => new Set(DEFAULT_PATTERN_STATUSES));
  const [minPatternQuality, setMinPatternQuality] = useState(DEFAULT_PATTERN_QUALITY);
  const [selectedPatternKey, setSelectedPatternKey] = useState<string | null>(null);
  const [enabledSeries, setEnabledSeries] = useState<Set<string>>(
    () => new Set(DEFAULT_ENABLED_SERIES),
  );
  const [showEvents, setShowEvents] = useState(true);
  const [enabledMarkerTypes, setEnabledMarkerTypes] = useState<Set<string>>(
    () => new Set(Object.keys(EVENT_REQUIREMENTS)),
  );
  const [hoveredCandle, setHoveredCandle] = useState<MarketCandle | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadingOlder, setLoadingOlder] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const requestIdRef = useRef(0);

  const coverage = useMemo(
    () => coverages.find((item) => item.timeframe === timeframe) ?? null,
    [coverages, timeframe],
  );

  const indicatorDefinitionByKey = useMemo(
    () => new Map(indicatorRegistry.map((item) => [item.key, item])),
    [indicatorRegistry],
  );

  const indicatorByTime = useMemo(
    () => new Map(indicators.map((item) => [item.open_time, item])),
    [indicators],
  );
  const displayCandle = hoveredCandle ?? candles.at(-1) ?? null;
  const displayIndicators = displayCandle
    ? (indicatorByTime.get(displayCandle.open_time) ?? null)
    : null;

  const availableMarkerDefinitions = useMemo(
    () => eventRegistry.filter((event) => eventIsAvailable(event.event_type, enabledSeries)),
    [enabledSeries, eventRegistry],
  );

  const visibleMarkerTypes = useMemo(
    () =>
      new Set(
        availableMarkerDefinitions
          .filter((event) => enabledMarkerTypes.has(event.event_type))
          .map((event) => event.event_type),
      ),
    [availableMarkerDefinitions, enabledMarkerTypes],
  );

  const visibleEvents = useMemo(
    () =>
      showEvents
        ? events.filter((event) => visibleMarkerTypes.has(event.event_type))
        : [],
    [events, showEvents, visibleMarkerTypes],
  );

  const displayEvents = useMemo(
    () =>
      displayCandle
        ? visibleEvents.filter((event) => event.open_time === displayCandle.open_time)
        : [],
    [displayCandle, visibleEvents],
  );

  const markerFamilies = useMemo(() => {
    const families = new Map<string, EventDefinition[]>();
    for (const event of availableMarkerDefinitions) {
      const current = families.get(event.family) ?? [];
      current.push(event);
      families.set(event.family, current);
    }
    return [...families.entries()];
  }, [availableMarkerDefinitions]);


  const filteredPatterns = useMemo(
    () =>
      patterns
        .filter(
          (pattern) =>
            enabledPatternTypes.has(pattern.pattern_type) &&
            enabledPatternStatuses.has(pattern.status) &&
            patternQuality(pattern) >= minPatternQuality,
        )
        .sort((left, right) => {
          const qualityDelta = patternQuality(right) - patternQuality(left);
          if (qualityDelta !== 0) return qualityDelta;
          return Date.parse(right.detected_at) - Date.parse(left.detected_at);
        }),
    [enabledPatternStatuses, enabledPatternTypes, minPatternQuality, patterns],
  );

  const selectedPattern = useMemo(
    () => patterns.find((pattern) => pattern.pattern_key === selectedPatternKey) ?? null,
    [patterns, selectedPatternKey],
  );

  const visiblePatterns = useMemo(
    () =>
      selectedPattern
        ? [selectedPattern]
        : filteredPatterns.slice(0, MAX_PATTERN_OVERLAYS),
    [filteredPatterns, selectedPattern],
  );

  const patternList = useMemo(
    () => filteredPatterns.slice(0, MAX_PATTERN_LIST_ITEMS),
    [filteredPatterns],
  );

  const visiblePatternKeys = useMemo(
    () => new Set(visiblePatterns.map((pattern) => pattern.pattern_key)),
    [visiblePatterns],
  );
  const visiblePatternTransitions = useMemo(
    () =>
      patternTransitions.filter(
        (transition) =>
          visiblePatternKeys.has(transition.pattern_key) &&
          (selectedPattern ? true : transition.status === "confirmed"),
      ),
    [patternTransitions, selectedPattern, visiblePatternKeys],
  );

  const selectedPatternPivots = useMemo(() => {
    if (!selectedPattern) return [];
    const keys = new Set(selectedPattern.points.map((point) => `${point.time}:${point.kind ?? ""}`));
    const matched = pivots.filter((pivot) => keys.has(`${pivot.pivot_time}:${pivot.kind}`));
    if (matched.length > 0) return matched;
    return selectedPattern.points
      .filter((point) => point.kind === "high" || point.kind === "low")
      .map((point) => ({
        kind: point.kind as "high" | "low",
        pivot_time: point.time,
        confirmed_at: point.confirmed_at ?? point.time,
        price: point.price,
        candle_provenance: selectedPattern.candle_provenance,
      }));
  }, [pivots, selectedPattern]);

  const patternFamilies = useMemo(() => {
    const families = new Map<string, PatternDefinition[]>();
    for (const definition of patternRegistry) {
      const current = families.get(definition.family) ?? [];
      current.push(definition);
      families.set(definition.family, current);
    }
    return [...families.entries()];
  }, [patternRegistry]);

  const loadedSynthetic = useMemo(
    () => candles.filter((candle) => candle.provenance === "synthetic_proxy").length,
    [candles],
  );

  const fetchWindow = useCallback(
    async (
      selectedTimeframe: string,
      from: string,
      to: string,
      limit: number,
    ): Promise<MarketWindow> => {
      const [nextCandles, nextIndicators, nextEvents, nextPatterns, nextPivots, nextTransitions] = await Promise.all([
        fetchCandles({ timeframe: selectedTimeframe, from, to, limit }),
        fetchIndicators({ timeframe: selectedTimeframe, from, to, limit }),
        fetchEvents({ timeframe: selectedTimeframe, from, to, limit: 5000 }),
        fetchPatterns({ timeframe: selectedTimeframe, from, to, limit: 500 }),
        fetchPatternPivots({ timeframe: selectedTimeframe, from, to, limit: 5000 }),
        fetchPatternTransitions({ timeframe: selectedTimeframe, from, to, limit: 5000 }),
      ]);
      return { candles: nextCandles, indicators: nextIndicators, events: nextEvents, patterns: nextPatterns, pivots: nextPivots, patternTransitions: nextTransitions };
    },
    [],
  );

  const fetchInitialWindow = useCallback(
    async (
      selectedTimeframe: string,
      selectedCoverage: MarketCoverage | null,
    ): Promise<MarketWindow> => {
      if (!selectedCoverage?.last_closed_open_time || selectedCoverage.closed_candle_count === 0) {
        return { candles: [], indicators: [], events: [], patterns: [], pivots: [], patternTransitions: [] };
      }
      const interval = timeframeToMs(selectedTimeframe);
      const lastClosed = Date.parse(selectedCoverage.last_closed_open_time);
      const from = clampIso(
        lastClosed - interval * (INITIAL_BARS - 1),
        selectedCoverage.first_open_time,
      );
      return fetchWindow(
        selectedTimeframe,
        from,
        selectedCoverage.last_closed_open_time,
        INITIAL_BARS,
      );
    },
    [fetchWindow],
  );

  useEffect(() => {
    let cancelled = false;
    const requestId = ++requestIdRef.current;

    async function initialize() {
      try {
        const [nextCoverages, nextIndicatorRegistry, nextEventRegistry, nextPatternRegistry] = await Promise.all([
          fetchMarketCoverage(), fetchIndicatorRegistry(), fetchEventRegistry(), fetchPatternRegistry(),
        ]);
        const nextCoverage = preferredCoverage(nextCoverages);
        const nextTimeframe = nextCoverage?.timeframe ?? null;
        const [window, status, nextPatternStatus] = nextTimeframe
          ? await Promise.all([fetchInitialWindow(nextTimeframe, nextCoverage), fetchAnalysisStatus(nextTimeframe), fetchPatternStatus(nextTimeframe)])
          : [{ candles: [], indicators: [], events: [], patterns: [], pivots: [], patternTransitions: [] } satisfies MarketWindow, null, null];

        if (cancelled || requestId !== requestIdRef.current) return;
        setCoverages(nextCoverages);
        setIndicatorRegistry(nextIndicatorRegistry);
        setEventRegistry(nextEventRegistry);
        setPatternRegistry(nextPatternRegistry);
        setEnabledPatternTypes((current) => current.size > 0 ? current : new Set(nextPatternRegistry.map((item) => item.pattern_type)));
        setTimeframe(nextTimeframe);
        setCandles(window.candles);
        setIndicators(window.indicators);
        setEvents(window.events);
        setPatterns(window.patterns);
        setPivots(window.pivots);
        setPatternTransitions(window.patternTransitions);
        setAnalysisStatus(status);
        setPatternStatus(nextPatternStatus);
        setSelectedPatternKey(null);
        setHoveredCandle(null);
        setError(null);
      } catch (reason: unknown) {
        if (cancelled || requestId !== requestIdRef.current) return;
        setCandles([]);
        setIndicators([]);
        setEvents([]);
        setPatterns([]);
        setPivots([]);
        setPatternTransitions([]);
        setError(reason instanceof Error ? reason.message : "Impossible de joindre FastAPI.");
      } finally {
        if (!cancelled && requestId === requestIdRef.current) setLoading(false);
      }
    }

    void initialize();
    return () => {
      cancelled = true;
    };
  }, [fetchInitialWindow]);

  const handleTimeframeChange = useCallback(
    async (selectedTimeframe: string) => {
      const selectedCoverage =
        coverages.find((item) => item.timeframe === selectedTimeframe) ?? null;
      const requestId = ++requestIdRef.current;
      setTimeframe(selectedTimeframe);
      setLoading(true);
      setError(null);
      setHoveredCandle(null);

      try {
        const [window, status, nextPatternStatus] = await Promise.all([fetchInitialWindow(selectedTimeframe, selectedCoverage), fetchAnalysisStatus(selectedTimeframe), fetchPatternStatus(selectedTimeframe)]);
        if (requestId !== requestIdRef.current) return;
        setCandles(window.candles);
        setIndicators(window.indicators);
        setEvents(window.events);
        setPatterns(window.patterns);
        setPivots(window.pivots);
        setPatternTransitions(window.patternTransitions);
        setAnalysisStatus(status);
        setPatternStatus(nextPatternStatus);
        setSelectedPatternKey(null);
      } catch (reason: unknown) {
        if (requestId !== requestIdRef.current) return;
        setCandles([]);
        setIndicators([]);
        setEvents([]);
        setPatterns([]);
        setPivots([]);
        setPatternTransitions([]);
        setError(reason instanceof Error ? reason.message : "Chargement analytique impossible.");
      } finally {
        if (requestId === requestIdRef.current) setLoading(false);
      }
    },
    [coverages, fetchInitialWindow],
  );

  const loadOlder = useCallback(async () => {
    if (!timeframe || !coverage?.first_open_time || candles.length === 0) return;
    const earliestMs = Date.parse(candles[0].open_time);
    const firstAvailableMs = Date.parse(coverage.first_open_time);
    if (earliestMs <= firstAvailableMs) return;

    setLoadingOlder(true);
    setError(null);
    try {
      const interval = timeframeToMs(timeframe);
      const toMs = earliestMs - interval;
      const from = clampIso(
        toMs - interval * (HISTORY_BATCH - 1),
        coverage.first_open_time,
      );
      const older = await fetchWindow(
        timeframe,
        from,
        new Date(toMs).toISOString(),
        HISTORY_BATCH,
      );
      setCandles((current) => mergeByTime(current, older.candles));
      setIndicators((current) => mergeByTime(current, older.indicators));
      setEvents((current) => mergeEvents(current, older.events));
      setPatterns((current) => {
        const byKey = new Map(current.map((item) => [item.pattern_key, item]));
        for (const item of older.patterns) byKey.set(item.pattern_key, item);
        return [...byKey.values()].sort((a, b) => Date.parse(a.detected_at) - Date.parse(b.detected_at));
      });
      setPivots((current) => mergePivots(current, older.pivots));
      setPatternTransitions((current) =>
        mergePatternTransitions(current, older.patternTransitions),
      );
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Chargement historique impossible.");
    } finally {
      setLoadingOlder(false);
    }
  }, [candles, coverage, fetchWindow, timeframe]);

  const handleRefresh = useCallback(async () => {
    const requestId = ++requestIdRef.current;
    setLoading(true);
    setError(null);
    setHoveredCandle(null);

    try {
      const [nextCoverages, nextIndicatorRegistry, nextEventRegistry, nextPatternRegistry] = await Promise.all([fetchMarketCoverage(), fetchIndicatorRegistry(), fetchEventRegistry(), fetchPatternRegistry()]);
      const nextTimeframe =
        timeframe && nextCoverages.some((item) => item.timeframe === timeframe)
          ? timeframe
          : (preferredCoverage(nextCoverages)?.timeframe ?? null);
      const nextCoverage =
        nextCoverages.find((item) => item.timeframe === nextTimeframe) ?? null;
      const [window, status, nextPatternStatus] = nextTimeframe
        ? await Promise.all([fetchInitialWindow(nextTimeframe, nextCoverage), fetchAnalysisStatus(nextTimeframe), fetchPatternStatus(nextTimeframe)])
        : [{ candles: [], indicators: [], events: [], patterns: [], pivots: [], patternTransitions: [] } satisfies MarketWindow, null, null];

      if (requestId !== requestIdRef.current) return;
      setCoverages(nextCoverages);
      setIndicatorRegistry(nextIndicatorRegistry);
      setEventRegistry(nextEventRegistry);
      setPatternRegistry(nextPatternRegistry);
      setEnabledPatternTypes((current) => current.size > 0 ? current : new Set(nextPatternRegistry.map((item) => item.pattern_type)));
      setTimeframe(nextTimeframe);
      setCandles(window.candles);
      setIndicators(window.indicators);
      setEvents(window.events);
      setPatterns(window.patterns);
      setPivots(window.pivots);
      setPatternTransitions(window.patternTransitions);
      setAnalysisStatus(status);
      setPatternStatus(nextPatternStatus);
    } catch (reason: unknown) {
      if (requestId !== requestIdRef.current) return;
      setError(reason instanceof Error ? reason.message : "Rafraîchissement impossible.");
    } finally {
      if (requestId === requestIdRef.current) setLoading(false);
    }
  }, [fetchInitialWindow, timeframe]);

  const toggleSeries = useCallback((key: string) => {
    setEnabledSeries((current) => {
      const next = new Set(current);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  }, []);

  const setGroupSeries = useCallback((group: IndicatorControlGroup, enabled: boolean) => {
    setEnabledSeries((current) => {
      const next = new Set(current);
      for (const config of seriesForGroup(group)) {
        if (enabled) next.add(config.key);
        else next.delete(config.key);
      }
      return next;
    });
  }, []);

  const resetDisplay = useCallback(() => {
    setEnabledSeries(new Set(DEFAULT_ENABLED_SERIES));
  }, []);

  const hideAllIndicators = useCallback(() => {
    setEnabledSeries(new Set());
  }, []);

  const toggleMarker = useCallback((eventType: string) => {
    setEnabledMarkerTypes((current) => {
      const next = new Set(current);
      if (next.has(eventType)) next.delete(eventType);
      else next.add(eventType);
      return next;
    });
  }, []);

  const setAvailableMarkers = useCallback(
    (enabled: boolean) => {
      setEnabledMarkerTypes((current) => {
        const next = new Set(current);
        for (const event of availableMarkerDefinitions) {
          if (enabled) next.add(event.event_type);
          else next.delete(event.event_type);
        }
        return next;
      });
    },
    [availableMarkerDefinitions],
  );

  const togglePatternType = useCallback((patternType: string) => {
    setEnabledPatternTypes((current) => { const next = new Set(current); if (next.has(patternType)) next.delete(patternType); else next.add(patternType); return next; });
  }, []);

  const togglePatternStatus = useCallback((status: ChartPatternStatus) => {
    setEnabledPatternStatuses((current) => { const next = new Set(current); if (next.has(status)) next.delete(status); else next.add(status); return next; });
  }, []);

  const hasOlder = Boolean(
    coverage?.first_open_time &&
      candles[0] &&
      Date.parse(candles[0].open_time) > Date.parse(coverage.first_open_time),
  );

  return (
    <main className="min-h-screen bg-background text-foreground">
      <div className="mx-auto flex w-full max-w-[1800px] flex-col gap-6 p-4 md:p-6">
        <header className="flex flex-col gap-2 md:flex-row md:items-end md:justify-between">
          <div>
            <p className="text-sm text-muted-foreground">Market analytics</p>
            <h1 className="text-2xl font-semibold tracking-tight">{appConfig.symbol}</h1>
            <p className="text-sm text-muted-foreground">
              Binance Spot · bougies closes · UTC · indicateurs P4.v1 · patterns {patternStatus?.registry_version ?? "—"}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <span className="rounded-md border px-2 py-1 text-xs text-muted-foreground">
              API {appConfig.apiBaseUrl}
            </span>
            <Button
              variant="outline"
              size="sm"
              onClick={() => void handleRefresh()}
              disabled={loading}
            >
              Recharger
            </Button>
          </div>
        </header>

        <Card>
          <CardHeader className="gap-4">
            <div className="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
              <div>
                <CardTitle>Prix BTCUSDC</CardTitle>
                <CardDescription>
                  TradingView Lightweight Charts™ · registries FastAPI · contrôles P4.3
                </CardDescription>
              </div>
              <div className="flex flex-wrap gap-2">
                {coverages.map((item) => (
                  <Button
                    key={item.timeframe}
                    size="sm"
                    variant={timeframe === item.timeframe ? "default" : "outline"}
                    onClick={() => void handleTimeframeChange(item.timeframe)}
                  >
                    {item.timeframe}
                    {item.closed_candle_count === 0 ? " · vide" : ""}
                  </Button>
                ))}
              </div>
            </div>
            <Separator />
            <div className="grid gap-3 text-sm sm:grid-cols-2 xl:grid-cols-6">
              <Stat label="Bougies" value={formatCompact(coverage?.candle_count)} />
              <Stat label="Natives" value={formatCompact(coverage?.native_candle_count)} />
              <Stat label="Proxy" value={formatCompact(coverage?.synthetic_candle_count)} />
              <Stat label="Gaps" value={String(coverage?.gap_count ?? 0)} />
              <Stat
                label="Snapshots"
                value={formatCompact(analysisStatus?.indicator_snapshots)}
              />
              <Stat label="Patterns" value={formatCompact(patternStatus?.patterns)} />
            </div>
          </CardHeader>

          <CardContent className="space-y-4">
            {error ? (
              <div className="rounded-lg border border-destructive/40 bg-destructive/5 p-3 text-sm text-destructive">
                {error}
              </div>
            ) : null}

            {!loading && candles.length > 0 && analysisStatus?.indicator_snapshots === 0 ? (
              <div className="rounded-lg border bg-muted/20 p-3 text-sm text-muted-foreground">
                Les bougies sont disponibles mais les indicateurs ne sont pas encore calculés pour {timeframe}. Lance <code>make analysis-build TIMEFRAME={timeframe}</code>, puis Recharger.
              </div>
            ) : null}

            <div className="rounded-lg border bg-muted/10 p-3">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-sm font-medium">Indicateurs affichés</p>
                  <p className="text-xs text-muted-foreground">
                    Chaque série peut être activée individuellement. Les panes se créent seulement si nécessaire.
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button type="button" size="sm" variant="outline" onClick={resetDisplay}>
                    Vue par défaut
                  </Button>
                  <Button type="button" size="sm" variant="outline" onClick={hideAllIndicators}>
                    Tout masquer
                  </Button>
                  <Toggle label="Markers" active={showEvents} onClick={() => setShowEvents((value) => !value)} />
                </div>
              </div>

              <div className="mt-3 grid gap-3 lg:grid-cols-2 2xl:grid-cols-3">
                {CONTROL_GROUPS.map((group) => {
                  const configs = seriesForGroup(group.id);
                  const activeCount = configs.filter((config) => enabledSeries.has(config.key)).length;
                  return (
                    <details
                      key={group.id}
                      className="rounded-lg border bg-background/50 p-3"
                    >
                      <summary className="cursor-pointer select-none text-sm font-medium">
                        {group.label} <span className="text-xs text-muted-foreground">({activeCount}/{configs.length})</span>
                      </summary>
                      <p className="mt-1 text-xs text-muted-foreground">{group.description}</p>
                      <div className="mt-3 flex flex-wrap gap-2">
                        {configs.map((config) => {
                          const definition = indicatorDefinitionByKey.get(config.key);
                          const label = definition?.label ?? FALLBACK_LABELS[config.key] ?? config.key;
                          return (
                            <Toggle
                              key={config.key}
                              label={label}
                              active={enabledSeries.has(config.key)}
                              title={definition?.description}
                              onClick={() => toggleSeries(config.key)}
                            />
                          );
                        })}
                      </div>
                      <div className="mt-3 flex gap-2">
                        <Button
                          type="button"
                          size="sm"
                          variant="ghost"
                          onClick={() => setGroupSeries(group.id, true)}
                        >
                          Tous
                        </Button>
                        <Button
                          type="button"
                          size="sm"
                          variant="ghost"
                          onClick={() => setGroupSeries(group.id, false)}
                        >
                          Aucun
                        </Button>
                      </div>
                    </details>
                  );
                })}
              </div>
            </div>

            <div className="space-y-4 rounded-lg border bg-muted/10 p-3">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <p className="text-sm font-medium">Figures chartistes</p>
                  <p className="text-xs text-muted-foreground">
                    P5.v2 · confirmé uniquement par défaut · qualité minimale · maximum {MAX_PATTERN_OVERLAYS} overlays hors focus.
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Toggle
                    label="Overlays"
                    active={showPatterns}
                    onClick={() => setShowPatterns((value) => !value)}
                  />
                  <Toggle
                    label="Markers patterns"
                    active={showPatternMarkers}
                    onClick={() => setShowPatternMarkers((value) => !value)}
                  />
                  <Toggle
                    label="Pivots globaux"
                    active={showPivots}
                    onClick={() => setShowPivots((value) => !value)}
                  />
                  {selectedPattern ? (
                    <Button type="button" size="sm" variant="outline" onClick={() => setSelectedPatternKey(null)}>
                      Quitter le focus
                    </Button>
                  ) : null}
                </div>
              </div>

              <div className="grid gap-3 lg:grid-cols-[minmax(0,1fr)_280px]">
                <div className="space-y-3">
                  <div className="rounded-md border bg-background/40 p-3">
                    <div className="flex items-center justify-between gap-3">
                      <div>
                        <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Qualité minimale</p>
                        <p className="text-sm font-medium">{minPatternQuality} / 100</p>
                      </div>
                      <Button type="button" size="sm" variant="ghost" onClick={() => setMinPatternQuality(DEFAULT_PATTERN_QUALITY)}>
                        Défaut {DEFAULT_PATTERN_QUALITY}
                      </Button>
                    </div>
                    <input
                      className="mt-3 w-full accent-foreground"
                      type="range"
                      min="0"
                      max="100"
                      step="5"
                      value={minPatternQuality}
                      onChange={(event) => {
                        setSelectedPatternKey(null);
                        setMinPatternQuality(Number(event.currentTarget.value));
                      }}
                      aria-label="Qualité minimale des figures"
                    />
                  </div>

                  <div className="grid gap-3 lg:grid-cols-2 2xl:grid-cols-4">
                    {patternFamilies.map(([family, definitions]) => (
                      <div key={family} className="rounded-md border bg-background/40 p-3">
                        <p className="mb-2 text-xs font-medium uppercase tracking-wide text-muted-foreground">
                          {family}
                        </p>
                        <div className="flex flex-wrap gap-2">
                          {definitions.map((definition) => (
                            <Toggle
                              key={definition.pattern_type}
                              label={definition.label}
                              title={definition.description}
                              active={enabledPatternTypes.has(definition.pattern_type)}
                              onClick={() => {
                                setSelectedPatternKey(null);
                                togglePatternType(definition.pattern_type);
                              }}
                            />
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>

                  <div className="flex flex-wrap gap-2">
                    {(Object.entries(PATTERN_STATUS_LABELS) as Array<[ChartPatternStatus, string]>).map(([statusName, label]) => (
                      <Toggle
                        key={statusName}
                        label={label}
                        active={enabledPatternStatuses.has(statusName)}
                        onClick={() => {
                          setSelectedPatternKey(null);
                          togglePatternStatus(statusName);
                        }}
                      />
                    ))}
                  </div>

                  <div className="flex flex-wrap gap-3 text-xs text-muted-foreground">
                    <span>{filteredPatterns.length} éligibles / {patterns.length} chargées</span>
                    <span>·</span>
                    <span>{visiblePatterns.length} overlay{visiblePatterns.length > 1 ? "s" : ""}</span>
                    <span>·</span>
                    <span>{patternStatus?.confirmed ?? 0} confirmées en base</span>
                  </div>
                </div>

                <div className="max-h-[430px] space-y-2 overflow-y-auto rounded-md border bg-background/40 p-2">
                  <div className="sticky top-0 z-10 bg-background/95 px-1 py-1 backdrop-blur">
                    <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Figures filtrées</p>
                    <p className="text-[11px] text-muted-foreground">Clique pour centrer et isoler une figure.</p>
                  </div>
                  {patternList.length > 0 ? patternList.map((pattern) => {
                    const quality = patternQuality(pattern);
                    const selected = selectedPatternKey === pattern.pattern_key;
                    return (
                      <button
                        key={pattern.pattern_key}
                        type="button"
                        className={`w-full rounded-md border p-2 text-left transition ${selected ? "border-foreground bg-muted" : "bg-background/60 hover:bg-muted/60"}`}
                        onClick={() => setSelectedPatternKey((current) => current === pattern.pattern_key ? null : pattern.pattern_key)}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="truncate text-xs font-medium">{pattern.label}</span>
                          <span className="rounded border px-1.5 py-0.5 text-[10px] tabular-nums">Q {formatNumber(quality, 0)}</span>
                        </div>
                        <div className="mt-1 flex items-center justify-between gap-2 text-[11px] text-muted-foreground">
                          <span>{PATTERN_STATUS_LABELS[pattern.status]}</span>
                          <span>{formatDate(pattern.detected_at)}</span>
                        </div>
                      </button>
                    );
                  }) : (
                    <p className="p-2 text-xs text-muted-foreground">Aucune figure ne correspond aux filtres.</p>
                  )}
                </div>
              </div>

              {selectedPattern ? (
                <div className="space-y-3 rounded-md border bg-background/60 p-3">
                  <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-5">
                    <Stat label="Pattern" value={selectedPattern.label} />
                    <Stat label="État" value={PATTERN_STATUS_LABELS[selectedPattern.status]} />
                    <Stat label="Qualité" value={`${formatNumber(patternQuality(selectedPattern), 1)} / 100`} />
                    <Stat label="Tendance préalable" value={patternPriorTrend(selectedPattern) ?? "—"} />
                    <Stat label="Détecté" value={formatDate(selectedPattern.detected_at)} />
                    <Stat label="Début" value={formatDate(selectedPattern.start_time)} />
                    <Stat label="Fin" value={formatDate(selectedPattern.end_time)} />
                    <Stat label="Confirmé" value={formatDate(selectedPattern.confirmed_at)} />
                    <Stat label="Breakout" value={selectedPattern.breakout_level == null ? "—" : formatNumber(selectedPattern.breakout_level, 2)} />
                    <Stat label="Provenance" value={selectedPattern.candle_provenance} />
                  </div>
                  {patternMetricEntries(selectedPattern).length > 0 ? (
                    <div className="flex flex-wrap gap-2 border-t pt-3">
                      {patternMetricEntries(selectedPattern).map(([label, value]) => (
                        <span key={label} className="rounded-md border bg-muted/20 px-2 py-1 text-[11px] text-muted-foreground">
                          {label}: <strong className="font-medium text-foreground">{typeof value === "number" ? formatNumber(value, 2) : value}</strong>
                        </span>
                      ))}
                    </div>
                  ) : null}
                </div>
              ) : null}
            </div>

            {showEvents ? (
              <div className="space-y-3 rounded-lg border bg-muted/10 p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="text-sm font-medium">Markers contextuels</p>
                    <p className="text-xs text-muted-foreground">
                      Un type d&apos;événement est proposé uniquement lorsque les séries nécessaires à son interprétation sont affichées.
                    </p>
                  </div>
                  {availableMarkerDefinitions.length > 0 ? (
                    <div className="flex gap-2">
                      <Button type="button" size="sm" variant="outline" onClick={() => setAvailableMarkers(true)}>
                        Tous
                      </Button>
                      <Button type="button" size="sm" variant="outline" onClick={() => setAvailableMarkers(false)}>
                        Aucun
                      </Button>
                    </div>
                  ) : null}
                </div>

                {markerFamilies.length > 0 ? (
                  <div className="grid gap-3 lg:grid-cols-2 2xl:grid-cols-3">
                    {markerFamilies.map(([family, definitions]) => (
                      <div key={family} className="rounded-md border bg-background/40 p-3">
                        <p className="mb-2 text-xs font-medium uppercase tracking-wide text-muted-foreground">
                          {family}
                        </p>
                        <div className="flex flex-wrap gap-2">
                          {definitions.map((definition) => (
                            <Toggle
                              key={definition.event_type}
                              label={definition.marker_text}
                              title={definition.label}
                              active={enabledMarkerTypes.has(definition.event_type)}
                              onClick={() => toggleMarker(definition.event_type)}
                            />
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-muted-foreground">
                    Active une série ayant des événements associés (EMA, RSI, MACD, ROC, ADX/DMI, Bollinger, Donchian, volume ou MFI).
                  </p>
                )}
              </div>
            ) : null}

            {loading ? (
              <div className="flex h-[620px] items-center justify-center rounded-lg border bg-muted/20 text-sm text-muted-foreground">
                Chargement des données marché et analytiques…
              </div>
            ) : candles.length === 0 ? (
              <div className="flex h-[420px] flex-col items-center justify-center gap-2 rounded-lg border bg-muted/20 p-6 text-center">
                <p className="font-medium">Aucune bougie disponible pour {timeframe ?? "ce timeframe"}.</p>
                <p className="max-w-xl text-sm text-muted-foreground">
                  Lance le backfill correspondant côté backend puis clique sur Recharger.
                </p>
              </div>
            ) : (
              <>
                <TradingViewChart
                  key={timeframe ?? "market-chart"}
                  timeframe={timeframe ?? ""}
                  candles={candles}
                  indicators={indicators}
                  events={visibleEvents}
                  patterns={visiblePatterns}
                  pivots={selectedPattern ? selectedPatternPivots : pivots}
                  patternTransitions={visiblePatternTransitions}
                  selectedPattern={selectedPattern}
                  enabledSeries={enabledSeries}
                  showEvents={showEvents}
                  showPatterns={showPatterns}
                  showPatternMarkers={showPatternMarkers}
                  showPivots={showPivots}
                  onHoverCandle={setHoveredCandle}
                />

                <div className="grid gap-3 xl:grid-cols-3">
                  {METRIC_GROUPS.map((group) => (
                    <div key={group.label} className="rounded-lg border bg-muted/10 p-3">
                      <p className="mb-3 text-xs font-medium text-muted-foreground">{group.label}</p>
                      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 xl:grid-cols-2 2xl:grid-cols-3">
                        {group.metrics.map((metric) => (
                          <IndicatorMetric
                            key={metric.key}
                            label={metric.label}
                            value={displayIndicators?.values[metric.key]}
                            digits={metric.digits}
                          />
                        ))}
                      </div>
                    </div>
                  ))}
                </div>

                <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
                  <div className="flex flex-wrap gap-x-5 gap-y-2 text-sm">
                    <Metric label="O" value={formatPrice(displayCandle?.open)} />
                    <Metric label="H" value={formatPrice(displayCandle?.high)} />
                    <Metric label="L" value={formatPrice(displayCandle?.low)} />
                    <Metric label="C" value={formatPrice(displayCandle?.close)} />
                    <Metric label="Vol" value={formatCompact(displayCandle?.volume)} />
                    <Metric label="UTC" value={formatDate(displayCandle?.open_time)} />
                    <Metric
                      label="Provenance"
                      value={
                        displayCandle?.provenance === "synthetic_proxy"
                          ? `proxy ${displayCandle.source_symbol ?? ""}`.trim()
                          : "native"
                      }
                    />
                  </div>
                  <Button
                    variant="outline"
                    size="sm"
                    disabled={!hasOlder || loadingOlder}
                    onClick={() => void loadOlder()}
                  >
                    {loadingOlder
                      ? "Chargement…"
                      : hasOlder
                        ? "Charger plus ancien"
                        : "Début de l'historique"}
                  </Button>
                </div>

                {displayEvents.length > 0 ? (
                  <div className="flex flex-wrap gap-2 text-xs">
                    <span className="text-muted-foreground">Événements à cette bougie :</span>
                    {displayEvents.map((event) => (
                      <span key={event.event_type} className="rounded-md border px-2 py-1">
                        {event.label}
                      </span>
                    ))}
                  </div>
                ) : null}

                <div className="flex flex-wrap gap-2 text-xs text-muted-foreground">
                  <span>{candles.length.toLocaleString("fr-FR")} bougies chargées</span>
                  <span>·</span>
                  <span>{indicators.length.toLocaleString("fr-FR")} snapshots chargés</span>
                  <span>·</span>
                  <span>{enabledSeries.size.toLocaleString("fr-FR")} séries actives</span>
                  <span>·</span>
                  <span>{visibleEvents.length.toLocaleString("fr-FR")} markers affichés / {events.length.toLocaleString("fr-FR")} events</span>
                  <span>·</span>
                  <span>{loadedSynthetic.toLocaleString("fr-FR")} proxy</span>
                  <span>·</span>
                  <span>{indicatorRegistry.length.toLocaleString("fr-FR")} définitions registry</span>
                </div>
              </>
            )}
          </CardContent>
        </Card>

        {timeframe ? (
          <ForwardAnalysisPanel
            key={timeframe}
            timeframe={timeframe}
            indicatorRegistry={indicatorRegistry}
            eventRegistry={eventRegistry}
            patternRegistry={patternRegistry}
          />
        ) : null}
      </div>
    </main>
  );
}

function Toggle({
  label,
  active,
  onClick,
  title,
}: {
  label: string;
  active: boolean;
  onClick: () => void;
  title?: string;
}) {
  return (
    <Button
      type="button"
      size="sm"
      variant={active ? "default" : "outline"}
      onClick={onClick}
      title={title}
    >
      {label}
    </Button>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border bg-muted/20 p-3">
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="mt-1 font-medium tabular-nums">{value}</p>
    </div>
  );
}

function IndicatorMetric({
  label,
  value,
  digits = 2,
}: {
  label: string;
  value: number | null | undefined;
  digits?: number;
}) {
  return (
    <div className="rounded-md border bg-background/50 p-2">
      <p className="text-[11px] text-muted-foreground">{label}</p>
      <p className="mt-1 text-sm font-medium tabular-nums">{formatNumber(value, digits)}</p>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <span>
      <span className="mr-1 text-xs text-muted-foreground">{label}</span>
      <span className="font-medium tabular-nums">{value}</span>
    </span>
  );
}
