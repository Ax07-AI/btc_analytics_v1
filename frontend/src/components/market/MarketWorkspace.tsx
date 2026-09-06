"use client";

import {
  type CSSProperties,
  type PointerEvent as ReactPointerEvent,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";

import { Button } from "@/components/ui/button";
import { ContextExplorerPanel } from "@/components/analysis/ContextExplorerPanel";
import { PatternCalibrationPanel } from "@/components/analysis/PatternCalibrationPanel";
import {
  ForwardAnalysisPanel,
  ForwardAnalysisResultsPanel,
} from "@/components/analysis/ForwardAnalysisPanel";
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
import type { AnalysisDefinitionRevision } from "@/lib/context-explorer/types";
import type { ForwardAnalysisResponse } from "@/lib/forward-analysis/types";
import { fetchCandles, fetchMarketCoverage } from "@/lib/market/api";
import { clampIso, timeframeToMs } from "@/lib/market/timeframes";
import type { MarketCandle, MarketCoverage } from "@/lib/market/types";
import type { PatternCalibrationCandidate } from "@/lib/pattern-calibration/types";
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
import { fetchZigZagRegistry, fetchZigZagStatus, fetchZigZagSwings } from "@/lib/zigzag/api";
import { labelZigZagSwings } from "@/lib/zigzag/structure";
import type { ZigZagDefinition, ZigZagStatus, ZigZagSwing } from "@/lib/zigzag/types";

const INITIAL_BARS = 1200;
const HISTORY_BATCH = 1200;
const WORKBENCH_LAYOUT_STORAGE_KEY = "btc-analytics:workbench-layout:v1";
const DEFAULT_LEFT_WIDTH = 280;
const DEFAULT_RIGHT_WIDTH = 370;
const DEFAULT_BOTTOM_HEIGHT = 300;
const COLLAPSED_RAIL_WIDTH = 54;
const COLLAPSED_BOTTOM_HEIGHT = 44;

type ResizeTarget = "left" | "right" | "bottom";

type WorkbenchLayoutPreferences = {
  leftWidth: number;
  rightWidth: number;
  bottomHeight: number;
  leftCollapsed: boolean;
  rightCollapsed: boolean;
  bottomCollapsed: boolean;
};

type WorkbenchGridStyle = CSSProperties & {
  "--workbench-left": string;
  "--workbench-right": string;
  "--workbench-bottom": string;
};

function clampNumber(value: number, minimum: number, maximum: number): number {
  return Math.min(Math.max(value, minimum), maximum);
}


type MarketWindow = {
  candles: MarketCandle[];
  indicators: IndicatorSnapshot[];
  events: TechnicalEvent[];
  patterns: ChartPattern[];
  pivots: PatternPivot[];
  patternTransitions: PatternTransition[];
  zigzagSwings: ZigZagSwing[];
};

type LeftTool = "market" | "indicators" | "markers" | "patterns" | "explorer";
type BottomTab = "results" | "occurrences" | "explorer" | "calibration";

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

function mergePatterns(current: ChartPattern[], incoming: ChartPattern[]): ChartPattern[] {
  const byKey = new Map(current.map((item) => [item.pattern_key, item]));
  for (const item of incoming) byKey.set(item.pattern_key, item);
  return [...byKey.values()].sort(
    (a, b) => Date.parse(a.detected_at) - Date.parse(b.detected_at),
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


function mergeZigZagSwings(current: ZigZagSwing[], incoming: ZigZagSwing[]): ZigZagSwing[] {
  const byIdentity = new Map<string, ZigZagSwing>();
  for (const swing of [...current, ...incoming]) {
    byIdentity.set(`${swing.pivot_time}:${swing.kind}`, swing);
  }
  return [...byIdentity.values()].sort(
    (a, b) => Date.parse(a.pivot_time) - Date.parse(b.pivot_time),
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
  const [zigzagDefinition, setZigZagDefinition] = useState<ZigZagDefinition | null>(null);
  const [zigzagStatus, setZigZagStatus] = useState<ZigZagStatus | null>(null);
  const [zigzagSwings, setZigZagSwings] = useState<ZigZagSwing[]>([]);
  const [showZigZag, setShowZigZag] = useState(false);
  const [showZigZagLabels, setShowZigZagLabels] = useState(true);
  const [showZigZagPivots, setShowZigZagPivots] = useState(true);
  const [showPatterns, setShowPatterns] = useState(true);
  const [showPatternMarkers, setShowPatternMarkers] = useState(true);
  const [showPivots, setShowPivots] = useState(false);
  const [enabledPatternTypes, setEnabledPatternTypes] = useState<Set<string>>(() => new Set());
  const [enabledPatternStatuses, setEnabledPatternStatuses] = useState<Set<ChartPatternStatus>>(() => new Set(DEFAULT_PATTERN_STATUSES));
  const [minPatternQuality, setMinPatternQuality] = useState(DEFAULT_PATTERN_QUALITY);
  const [selectedPatternKey, setSelectedPatternKey] = useState<string | null>(null);
  const [selectedCalibrationCandidate, setSelectedCalibrationCandidate] = useState<PatternCalibrationCandidate | null>(null);
  const [calibrationFocusRange, setCalibrationFocusRange] = useState<{ from: string; to: string } | null>(null);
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
  const [loadedDefinition, setLoadedDefinition] = useState<AnalysisDefinitionRevision | null>(null);
  const [loadedDefinitionToken, setLoadedDefinitionToken] = useState(0);
  const [focusAnchorTime, setFocusAnchorTime] = useState<string | null>(null);
  const [leftTool, setLeftTool] = useState<LeftTool>("indicators");
  const [bottomTab, setBottomTab] = useState<BottomTab>("results");
  const [forwardResult, setForwardResult] = useState<ForwardAnalysisResponse | null>(null);
  const [leftSidebarWidth, setLeftSidebarWidth] = useState(DEFAULT_LEFT_WIDTH);
  const [rightSidebarWidth, setRightSidebarWidth] = useState(DEFAULT_RIGHT_WIDTH);
  const [bottomPanelHeight, setBottomPanelHeight] = useState(DEFAULT_BOTTOM_HEIGHT);
  const [leftCollapsed, setLeftCollapsed] = useState(false);
  const [rightCollapsed, setRightCollapsed] = useState(false);
  const [bottomCollapsed, setBottomCollapsed] = useState(false);
  const [layoutHydrated, setLayoutHydrated] = useState(false);
  const requestIdRef = useRef(0);

  useEffect(() => {
    let cancelled = false;
    const frameId = window.requestAnimationFrame(() => {
      if (cancelled) return;

      try {
        const stored = window.localStorage.getItem(WORKBENCH_LAYOUT_STORAGE_KEY);
        if (stored) {
          const parsed = JSON.parse(stored) as Partial<WorkbenchLayoutPreferences>;
          if (typeof parsed.leftWidth === "number") {
            setLeftSidebarWidth(clampNumber(parsed.leftWidth, 220, 420));
          }
          if (typeof parsed.rightWidth === "number") {
            setRightSidebarWidth(clampNumber(parsed.rightWidth, 300, 520));
          }
          if (typeof parsed.bottomHeight === "number") {
            setBottomPanelHeight(clampNumber(parsed.bottomHeight, 180, 520));
          }
          if (typeof parsed.leftCollapsed === "boolean") {
            setLeftCollapsed(parsed.leftCollapsed);
          }
          if (typeof parsed.rightCollapsed === "boolean") {
            setRightCollapsed(parsed.rightCollapsed);
          }
          if (typeof parsed.bottomCollapsed === "boolean") {
            setBottomCollapsed(parsed.bottomCollapsed);
          }
        }
      } catch {
        // A malformed local preference must never prevent the workbench from loading.
      } finally {
        if (!cancelled) setLayoutHydrated(true);
      }
    });

    return () => {
      cancelled = true;
      window.cancelAnimationFrame(frameId);
    };
  }, []);

  useEffect(() => {
    if (!layoutHydrated) return;
    const preferences: WorkbenchLayoutPreferences = {
      leftWidth: leftSidebarWidth,
      rightWidth: rightSidebarWidth,
      bottomHeight: bottomPanelHeight,
      leftCollapsed,
      rightCollapsed,
      bottomCollapsed,
    };
    try {
      window.localStorage.setItem(WORKBENCH_LAYOUT_STORAGE_KEY, JSON.stringify(preferences));
    } catch {
      // Layout persistence is optional; browser storage restrictions must not break the UI.
    }
  }, [
    bottomCollapsed,
    bottomPanelHeight,
    layoutHydrated,
    leftCollapsed,
    leftSidebarWidth,
    rightCollapsed,
    rightSidebarWidth,
  ]);

  const resetWorkbenchLayout = useCallback(() => {
    setLeftSidebarWidth(DEFAULT_LEFT_WIDTH);
    setRightSidebarWidth(DEFAULT_RIGHT_WIDTH);
    setBottomPanelHeight(DEFAULT_BOTTOM_HEIGHT);
    setLeftCollapsed(false);
    setRightCollapsed(false);
    setBottomCollapsed(false);
  }, []);

  useEffect(() => {
    function handleWorkbenchShortcut(event: KeyboardEvent) {
      const target = event.target as HTMLElement | null;
      if (target?.closest("input, textarea, select, [contenteditable='true']")) return;
      if (!event.altKey || event.ctrlKey || event.metaKey) return;

      if (event.key === "1") {
        event.preventDefault();
        setLeftCollapsed((value) => !value);
      } else if (event.key === "2") {
        event.preventDefault();
        setRightCollapsed((value) => !value);
      } else if (event.key === "3") {
        event.preventDefault();
        setBottomCollapsed((value) => !value);
      } else if (event.key === "0") {
        event.preventDefault();
        resetWorkbenchLayout();
      }
    }

    window.addEventListener("keydown", handleWorkbenchShortcut);
    return () => window.removeEventListener("keydown", handleWorkbenchShortcut);
  }, [resetWorkbenchLayout]);

  const beginResize = useCallback(
    (target: ResizeTarget, event: ReactPointerEvent<HTMLDivElement>) => {
      if (event.button !== 0) return;
      event.preventDefault();
      const startX = event.clientX;
      const startY = event.clientY;
      const initialLeft = leftSidebarWidth;
      const initialRight = rightSidebarWidth;
      const initialBottom = bottomPanelHeight;
      const body = document.body;
      const previousCursor = body.style.cursor;
      const previousUserSelect = body.style.userSelect;
      body.style.cursor = target === "bottom" ? "row-resize" : "col-resize";
      body.style.userSelect = "none";

      const handlePointerMove = (moveEvent: PointerEvent) => {
        if (target === "left") {
          setLeftSidebarWidth(clampNumber(initialLeft + moveEvent.clientX - startX, 220, 420));
        } else if (target === "right") {
          setRightSidebarWidth(clampNumber(initialRight - (moveEvent.clientX - startX), 300, 520));
        } else {
          setBottomPanelHeight(clampNumber(initialBottom - (moveEvent.clientY - startY), 180, 520));
        }
      };

      const stopResize = () => {
        window.removeEventListener("pointermove", handlePointerMove);
        window.removeEventListener("pointerup", stopResize);
        window.removeEventListener("pointercancel", stopResize);
        body.style.cursor = previousCursor;
        body.style.userSelect = previousUserSelect;
      };

      window.addEventListener("pointermove", handlePointerMove);
      window.addEventListener("pointerup", stopResize);
      window.addEventListener("pointercancel", stopResize);
    },
    [bottomPanelHeight, leftSidebarWidth, rightSidebarWidth],
  );

  const workbenchGridStyle = useMemo<WorkbenchGridStyle>(
    () => ({
      "--workbench-left": `${leftCollapsed ? COLLAPSED_RAIL_WIDTH : leftSidebarWidth}px`,
      "--workbench-right": `${rightCollapsed ? COLLAPSED_RAIL_WIDTH : rightSidebarWidth}px`,
      "--workbench-bottom": `${bottomCollapsed ? COLLAPSED_BOTTOM_HEIGHT : bottomPanelHeight}px`,
    }),
    [
      bottomCollapsed,
      bottomPanelHeight,
      leftCollapsed,
      leftSidebarWidth,
      rightCollapsed,
      rightSidebarWidth,
    ],
  );

  const coverage = useMemo(
    () => coverages.find((item) => item.timeframe === timeframe) ?? null,
    [coverages, timeframe],
  );

  const indicatorDefinitionByKey = useMemo(
    () => new Map(indicatorRegistry.map((item) => [item.key, item])),
    [indicatorRegistry],
  );

  const displayCandle = hoveredCandle ?? candles.at(-1) ?? null;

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

  const labeledZigZagSwings = useMemo(
    () => labelZigZagSwings(zigzagSwings),
    [zigzagSwings],
  );

  const recentZigZagSwings = useMemo(
    () => labeledZigZagSwings.slice(-8).reverse(),
    [labeledZigZagSwings],
  );

  const fetchWindow = useCallback(
    async (
      selectedTimeframe: string,
      from: string,
      to: string,
      limit: number,
    ): Promise<MarketWindow> => {
      const [nextCandles, nextIndicators, nextEvents, nextPatterns, nextPivots, nextTransitions, nextZigZagSwings] = await Promise.all([
        fetchCandles({ timeframe: selectedTimeframe, from, to, limit }),
        fetchIndicators({ timeframe: selectedTimeframe, from, to, limit }),
        fetchEvents({ timeframe: selectedTimeframe, from, to, limit: 5000 }),
        fetchPatterns({ timeframe: selectedTimeframe, from, to, limit: 500 }),
        fetchPatternPivots({ timeframe: selectedTimeframe, from, to, limit: 5000 }),
        fetchPatternTransitions({ timeframe: selectedTimeframe, from, to, limit: 5000 }),
        fetchZigZagSwings({ timeframe: selectedTimeframe, from, to, limit: 5000 }),
      ]);
      return { candles: nextCandles, indicators: nextIndicators, events: nextEvents, patterns: nextPatterns, pivots: nextPivots, patternTransitions: nextTransitions, zigzagSwings: nextZigZagSwings };
    },
    [],
  );

  const handleLoadAnalysisRevision = useCallback((revision: AnalysisDefinitionRevision) => {
    setLoadedDefinition(revision);
    setLoadedDefinitionToken((value) => value + 1);
    setForwardResult(null);
    setBottomTab("results");
  }, []);

  const handleNewAnalysisDraft = useCallback(() => {
    setLoadedDefinition(null);
    setLoadedDefinitionToken((value) => value + 1);
    setForwardResult(null);
    setBottomTab("results");
  }, []);

  const handleFocusAnalysisOccurrence = useCallback(
    async (anchorTime: string) => {
      if (!timeframe || !coverage?.first_open_time || !coverage.last_closed_open_time) return;
      const anchorMs = Date.parse(anchorTime);
      if (!Number.isFinite(anchorMs)) return;
      const interval = timeframeToMs(timeframe);
      const firstMs = Date.parse(coverage.first_open_time);
      const lastMs = Date.parse(coverage.last_closed_open_time);
      const fromMs = Math.max(firstMs, anchorMs - interval * 90);
      const toMs = Math.min(lastMs, anchorMs + interval * 90);
      const requestId = ++requestIdRef.current;
      setLoading(true);
      setError(null);
      try {
        const window = await fetchWindow(
          timeframe,
          new Date(fromMs).toISOString(),
          new Date(toMs).toISOString(),
          181,
        );
        if (requestId !== requestIdRef.current) return;
        setCandles(window.candles);
        setIndicators(window.indicators);
        setEvents(window.events);
        setPatterns(window.patterns);
        setPivots(window.pivots);
        setPatternTransitions(window.patternTransitions);
        setZigZagSwings(window.zigzagSwings);
        setHoveredCandle(null);
        setSelectedPatternKey(null);
        setSelectedCalibrationCandidate(null);
        setCalibrationFocusRange(null);
        setFocusAnchorTime(anchorTime);
        requestAnimationFrame(() => {
          document.getElementById("market-chart-section")?.scrollIntoView({
            behavior: "smooth",
            block: "start",
          });
        });
      } catch (reason: unknown) {
        if (requestId !== requestIdRef.current) return;
        setError(reason instanceof Error ? reason.message : "Navigation vers l'occurrence impossible.");
      } finally {
        if (requestId === requestIdRef.current) setLoading(false);
      }
    },
    [coverage, fetchWindow, timeframe],
  );

  const handleSelectCalibrationCandidate = useCallback(
    (candidate: PatternCalibrationCandidate | null) => {
      setSelectedCalibrationCandidate(candidate);
      setCalibrationFocusRange(null);
      if (!candidate) return;
      setSelectedPatternKey(null);
      setFocusAnchorTime(null);
    },
    [],
  );

  const handleFocusCalibrationCandidate = useCallback(
    async (candidate: PatternCalibrationCandidate) => {
      setSelectedCalibrationCandidate(candidate);
      setSelectedPatternKey(null);
      setFocusAnchorTime(null);
      if (!timeframe || !coverage?.first_open_time || !coverage.last_closed_open_time) {
        setCalibrationFocusRange({ from: candidate.start_time, to: candidate.end_time });
        return;
      }

      const interval = timeframeToMs(timeframe);
      const startMs = Date.parse(candidate.start_time);
      const endMs = Date.parse(candidate.end_time);
      if (!Number.isFinite(startMs) || !Number.isFinite(endMs)) return;

      const firstMs = Date.parse(coverage.first_open_time);
      const lastMs = Date.parse(coverage.last_closed_open_time);
      const fromMs = Math.max(firstMs, startMs - interval * 40);
      const toMs = Math.min(lastMs, endMs + interval * 40);

      const loadedFromMs = candles.length > 0 ? Date.parse(candles[0].open_time) : Number.NaN;
      const loadedToMs = candles.length > 0 ? Date.parse(candles[candles.length - 1].open_time) : Number.NaN;
      const contextAlreadyLoaded =
        Number.isFinite(loadedFromMs) &&
        Number.isFinite(loadedToMs) &&
        loadedFromMs <= fromMs &&
        loadedToMs >= toMs;

      if (!contextAlreadyLoaded) {
        let fetchFromMs = fromMs;
        let fetchToMs = toMs;
        if (Number.isFinite(loadedFromMs) && Number.isFinite(loadedToMs)) {
          const unionFromMs = Math.min(loadedFromMs, fromMs);
          const unionToMs = Math.max(loadedToMs, toMs);
          const unionBars = Math.max(1, Math.ceil((unionToMs - unionFromMs) / interval) + 1);
          if (unionBars <= 5000) {
            fetchFromMs = unionFromMs;
            fetchToMs = unionToMs;
          }
        }
        const limit = Math.min(
          5000,
          Math.max(1, Math.ceil((fetchToMs - fetchFromMs) / interval) + 1),
        );
        const requestId = ++requestIdRef.current;
        setLoading(true);
        setError(null);
        setHoveredCandle(null);

        try {
          const window = await fetchWindow(
            timeframe,
            new Date(fetchFromMs).toISOString(),
            new Date(fetchToMs).toISOString(),
            limit,
          );
          if (requestId !== requestIdRef.current) return;
          setCandles((current) => mergeByTime(current, window.candles));
          setIndicators((current) => mergeByTime(current, window.indicators));
          setEvents((current) => mergeEvents(current, window.events));
          setPatterns((current) => mergePatterns(current, window.patterns));
          setPivots((current) => mergePivots(current, window.pivots));
          setPatternTransitions((current) =>
            mergePatternTransitions(current, window.patternTransitions),
          );
          setZigZagSwings((current) => mergeZigZagSwings(current, window.zigzagSwings));
        } catch (reason: unknown) {
          if (requestId !== requestIdRef.current) return;
          setError(reason instanceof Error ? reason.message : "Navigation vers le candidat impossible.");
          return;
        } finally {
          if (requestId === requestIdRef.current) setLoading(false);
        }
      }

      setCalibrationFocusRange({ from: candidate.start_time, to: candidate.end_time });
      requestAnimationFrame(() => {
        document.getElementById("market-chart-section")?.scrollIntoView({
          behavior: "smooth",
          block: "start",
        });
      });
    },
    [candles, coverage, fetchWindow, timeframe],
  );

  const fetchInitialWindow = useCallback(
    async (
      selectedTimeframe: string,
      selectedCoverage: MarketCoverage | null,
    ): Promise<MarketWindow> => {
      if (!selectedCoverage?.last_closed_open_time || selectedCoverage.closed_candle_count === 0) {
        return { candles: [], indicators: [], events: [], patterns: [], pivots: [], patternTransitions: [], zigzagSwings: [] };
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
        const [nextCoverages, nextIndicatorRegistry, nextEventRegistry, nextPatternRegistry, nextZigZagDefinition] = await Promise.all([
          fetchMarketCoverage(), fetchIndicatorRegistry(), fetchEventRegistry(), fetchPatternRegistry(), fetchZigZagRegistry(),
        ]);
        const nextCoverage = preferredCoverage(nextCoverages);
        const nextTimeframe = nextCoverage?.timeframe ?? null;
        const [window, status, nextPatternStatus, nextZigZagStatus] = nextTimeframe
          ? await Promise.all([fetchInitialWindow(nextTimeframe, nextCoverage), fetchAnalysisStatus(nextTimeframe), fetchPatternStatus(nextTimeframe), fetchZigZagStatus(nextTimeframe)])
          : [{ candles: [], indicators: [], events: [], patterns: [], pivots: [], patternTransitions: [], zigzagSwings: [] } satisfies MarketWindow, null, null, null];

        if (cancelled || requestId !== requestIdRef.current) return;
        setCoverages(nextCoverages);
        setIndicatorRegistry(nextIndicatorRegistry);
        setEventRegistry(nextEventRegistry);
        setPatternRegistry(nextPatternRegistry);
        setZigZagDefinition(nextZigZagDefinition);
        setEnabledPatternTypes((current) => current.size > 0 ? current : new Set(nextPatternRegistry.map((item) => item.pattern_type)));
        setTimeframe(nextTimeframe);
        setCandles(window.candles);
        setIndicators(window.indicators);
        setEvents(window.events);
        setPatterns(window.patterns);
        setPivots(window.pivots);
        setPatternTransitions(window.patternTransitions);
        setZigZagSwings(window.zigzagSwings);
        setAnalysisStatus(status);
        setPatternStatus(nextPatternStatus);
        setZigZagStatus(nextZigZagStatus);
        setSelectedPatternKey(null);
        setSelectedCalibrationCandidate(null);
        setCalibrationFocusRange(null);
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
        setZigZagSwings([]);
        setZigZagStatus(null);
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
      setLoadedDefinition(null);
      setFocusAnchorTime(null);
      setSelectedCalibrationCandidate(null);
      setCalibrationFocusRange(null);
      setLoading(true);
      setError(null);
      setHoveredCandle(null);

      try {
        const [window, status, nextPatternStatus, nextZigZagStatus] = await Promise.all([fetchInitialWindow(selectedTimeframe, selectedCoverage), fetchAnalysisStatus(selectedTimeframe), fetchPatternStatus(selectedTimeframe), fetchZigZagStatus(selectedTimeframe)]);
        if (requestId !== requestIdRef.current) return;
        setCandles(window.candles);
        setIndicators(window.indicators);
        setEvents(window.events);
        setPatterns(window.patterns);
        setPivots(window.pivots);
        setPatternTransitions(window.patternTransitions);
        setZigZagSwings(window.zigzagSwings);
        setAnalysisStatus(status);
        setPatternStatus(nextPatternStatus);
        setZigZagStatus(nextZigZagStatus);
        setSelectedPatternKey(null);
        setSelectedCalibrationCandidate(null);
        setCalibrationFocusRange(null);
      } catch (reason: unknown) {
        if (requestId !== requestIdRef.current) return;
        setCandles([]);
        setIndicators([]);
        setEvents([]);
        setPatterns([]);
        setPivots([]);
        setPatternTransitions([]);
        setZigZagSwings([]);
        setZigZagStatus(null);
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
      setPatterns((current) => mergePatterns(current, older.patterns));
      setPivots((current) => mergePivots(current, older.pivots));
      setPatternTransitions((current) =>
        mergePatternTransitions(current, older.patternTransitions),
      );
      setZigZagSwings((current) => mergeZigZagSwings(current, older.zigzagSwings));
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
    setFocusAnchorTime(null);
    setSelectedCalibrationCandidate(null);
    setCalibrationFocusRange(null);

    try {
      const [nextCoverages, nextIndicatorRegistry, nextEventRegistry, nextPatternRegistry, nextZigZagDefinition] = await Promise.all([fetchMarketCoverage(), fetchIndicatorRegistry(), fetchEventRegistry(), fetchPatternRegistry(), fetchZigZagRegistry()]);
      const nextTimeframe =
        timeframe && nextCoverages.some((item) => item.timeframe === timeframe)
          ? timeframe
          : (preferredCoverage(nextCoverages)?.timeframe ?? null);
      const nextCoverage =
        nextCoverages.find((item) => item.timeframe === nextTimeframe) ?? null;
      const [window, status, nextPatternStatus, nextZigZagStatus] = nextTimeframe
        ? await Promise.all([fetchInitialWindow(nextTimeframe, nextCoverage), fetchAnalysisStatus(nextTimeframe), fetchPatternStatus(nextTimeframe), fetchZigZagStatus(nextTimeframe)])
        : [{ candles: [], indicators: [], events: [], patterns: [], pivots: [], patternTransitions: [], zigzagSwings: [] } satisfies MarketWindow, null, null, null];

      if (requestId !== requestIdRef.current) return;
      setCoverages(nextCoverages);
      setIndicatorRegistry(nextIndicatorRegistry);
      setEventRegistry(nextEventRegistry);
      setPatternRegistry(nextPatternRegistry);
      setZigZagDefinition(nextZigZagDefinition);
      setEnabledPatternTypes((current) => current.size > 0 ? current : new Set(nextPatternRegistry.map((item) => item.pattern_type)));
      setTimeframe(nextTimeframe);
      setCandles(window.candles);
      setIndicators(window.indicators);
      setEvents(window.events);
      setPatterns(window.patterns);
      setPivots(window.pivots);
      setPatternTransitions(window.patternTransitions);
      setZigZagSwings(window.zigzagSwings);
      setAnalysisStatus(status);
      setPatternStatus(nextPatternStatus);
      setZigZagStatus(nextZigZagStatus);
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
      <div className="flex min-h-screen flex-col">
        <header className="shrink-0 border-b bg-background/95 px-4 py-3 backdrop-blur md:px-5">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
            <div className="flex min-w-0 items-center gap-4">
              <div className="min-w-0">
                <div className="flex items-baseline gap-2">
                  <h1 className="text-xl font-semibold tracking-tight">BTC Analytics</h1>
                  <span className="hidden text-xs text-muted-foreground sm:inline">Observer · contextualiser · mesurer</span>
                </div>
                <p className="truncate text-xs text-muted-foreground">
                  Binance Spot · {appConfig.symbol} · UTC · bougies closes
                </p>
              </div>
              <div className="hidden h-8 w-px bg-border lg:block" />
              <div className="flex flex-wrap gap-1.5">
                {coverages.map((item) => (
                  <Button
                    key={item.timeframe}
                    size="sm"
                    variant={timeframe === item.timeframe ? "default" : "outline"}
                    onClick={() => void handleTimeframeChange(item.timeframe)}
                  >
                    {item.timeframe}
                  </Button>
                ))}
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Button
                variant="ghost"
                size="sm"
                className="hidden xl:inline-flex"
                onClick={resetWorkbenchLayout}
                title="Réinitialiser la disposition · Alt+0"
              >
                Disposition
              </Button>
              <span className="hidden rounded-md border px-2 py-1 text-[11px] text-muted-foreground xl:inline">
                API {appConfig.apiBaseUrl}
              </span>
              <Button variant="outline" size="sm" onClick={() => void handleRefresh()} disabled={loading}>
                {loading ? "Sync…" : "Recharger"}
              </Button>
            </div>
          </div>
        </header>

        <div
          className="grid min-h-0 flex-1 grid-cols-1 gap-3 p-3 xl:h-[calc(100vh-73px)] xl:grid-cols-[var(--workbench-left)_minmax(0,1fr)_var(--workbench-right)] xl:grid-rows-[minmax(0,1fr)_var(--workbench-bottom)] xl:gap-0 xl:p-0"
          style={workbenchGridStyle}
        >
          <aside className="relative order-2 flex min-h-0 flex-col overflow-hidden rounded-xl border bg-muted/10 xl:order-none xl:col-start-1 xl:row-start-1 xl:row-span-2 xl:rounded-none xl:border-y-0 xl:border-l-0">
            <div className={`shrink-0 border-b ${leftCollapsed ? "flex justify-center p-2" : "p-3"}`}>
              {leftCollapsed ? (
                <Button type="button" size="sm" variant="ghost" className="h-8 w-8 p-0" onClick={() => setLeftCollapsed(false)} title="Déployer Exploration · Alt+1">»</Button>
              ) : (
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="font-semibold">Exploration</p>
                    <p className="text-xs text-muted-foreground">Outils marché et overlays</p>
                  </div>
                  <Button type="button" size="sm" variant="ghost" className="h-8 w-8 p-0" onClick={() => setLeftCollapsed(true)} title="Replier Exploration · Alt+1">«</Button>
                </div>
              )}
            </div>

            {leftCollapsed ? (
              <nav className="flex min-h-0 flex-1 flex-col items-center gap-2 overflow-y-auto py-2">
                <SidebarRailButton label="M" title="Marché" active={leftTool === "market"} onClick={() => { setLeftTool("market"); setLeftCollapsed(false); }} />
                <SidebarRailButton label="I" title="Indicateurs" active={leftTool === "indicators"} onClick={() => { setLeftTool("indicators"); setLeftCollapsed(false); }} />
                <SidebarRailButton label="Mk" title="Markers" active={leftTool === "markers"} onClick={() => { setLeftTool("markers"); setLeftCollapsed(false); }} />
                <SidebarRailButton label="F" title="Figures chartistes" active={leftTool === "patterns"} onClick={() => { setLeftTool("patterns"); setLeftCollapsed(false); }} />
                <SidebarRailButton label="A" title="Analyses sauvegardées / Runs" active={leftTool === "explorer"} onClick={() => { setLeftTool("explorer"); setBottomTab("explorer"); setLeftCollapsed(false); }} />
              </nav>
            ) : (
              <>
                <nav className="shrink-0 space-y-1 border-b p-2">
                  <SidebarNavButton label="Marché" active={leftTool === "market"} onClick={() => setLeftTool("market")} />
                  <SidebarNavButton label="Indicateurs" active={leftTool === "indicators"} onClick={() => setLeftTool("indicators")} />
                  <SidebarNavButton label="Markers" active={leftTool === "markers"} onClick={() => setLeftTool("markers")} />
                  <SidebarNavButton label="Figures chartistes" active={leftTool === "patterns"} onClick={() => setLeftTool("patterns")} />
                  <SidebarNavButton
                    label="Analyses sauvegardées / Runs"
                    active={leftTool === "explorer"}
                    onClick={() => {
                      setLeftTool("explorer");
                      setBottomTab("explorer");
                    }}
                  />
                </nav>

                <div className="min-h-0 flex-1 overflow-y-auto p-3">
              {leftTool === "market" ? (
                <div className="space-y-3">
                  <div className="grid grid-cols-2 gap-2">
                    <Stat label="Bougies" value={formatCompact(coverage?.candle_count)} />
                    <Stat label="Natives" value={formatCompact(coverage?.native_candle_count)} />
                    <Stat label="Proxy" value={formatCompact(coverage?.synthetic_candle_count)} />
                    <Stat label="Gaps" value={String(coverage?.gap_count ?? 0)} />
                  </div>
                  <div className="rounded-lg border bg-background/60 p-3 text-xs text-muted-foreground">
                    <p>Snapshots : {formatCompact(analysisStatus?.indicator_snapshots)}</p>
                    <p className="mt-1">Patterns : {formatCompact(patternStatus?.patterns)}</p>
                    <p className="mt-1">Registry patterns : {patternStatus?.registry_version ?? "—"}</p>
                    <p className="mt-1">ZigZag : {formatCompact(zigzagStatus?.swings)} swings · {zigzagStatus?.registry_version ?? "—"}</p>
                  </div>
                  <Button variant="outline" size="sm" className="w-full" disabled={!hasOlder || loadingOlder} onClick={() => void loadOlder()}>
                    {loadingOlder ? "Chargement…" : hasOlder ? "Charger plus ancien" : "Début de l'historique"}
                  </Button>
                </div>
              ) : null}

              {leftTool === "indicators" ? (
                <div className="space-y-3">
                  <details open className="rounded-lg border bg-background/60 p-3">
                    <summary className="cursor-pointer select-none text-sm font-medium">Structure · ZigZag</summary>
                    <p className="mt-1 text-xs text-muted-foreground">{zigzagDefinition?.label ?? "ZigZag ATR"} · swings confirmés uniquement</p>
                    <div className="mt-3 flex flex-wrap gap-1.5">
                      <Toggle label="Afficher" active={showZigZag} onClick={() => setShowZigZag((value) => !value)} />
                      <Toggle label="HH/HL/LH/LL" active={showZigZagLabels} onClick={() => setShowZigZagLabels((value) => !value)} />
                      <Toggle label="Pivots" active={showZigZagPivots} onClick={() => setShowZigZagPivots((value) => !value)} />
                    </div>
                    <div className="mt-3 grid grid-cols-3 gap-2 text-xs">
                      <Stat label="Swings" value={formatCompact(zigzagStatus?.swings)} />
                      <Stat label="Highs" value={formatCompact(zigzagStatus?.highs)} />
                      <Stat label="Lows" value={formatCompact(zigzagStatus?.lows)} />
                    </div>
                    <div className="mt-3 rounded-md border bg-muted/20 p-2 text-[11px] text-muted-foreground">
                      <p>Seuil : {zigzagStatus ? `${formatNumber(zigzagStatus.reversal_atr, 1)} × ATR${zigzagStatus.atr_period}` : "—"}</p>
                      <p className="mt-1">Dernière confirmation : {formatDate(zigzagStatus?.last_confirmed_at)}</p>
                    </div>
                    {recentZigZagSwings.length > 0 ? (
                      <div className="mt-3 space-y-1.5">
                        <p className="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">Derniers swings chargés</p>
                        {recentZigZagSwings.map((swing) => (
                          <div key={`${swing.pivot_time}:${swing.kind}`} className="rounded-md border bg-background/70 p-2 text-[11px]">
                            <div className="flex items-center justify-between gap-2">
                              <span className="font-semibold">{swing.structure_label} · {swing.kind === "high" ? "High" : "Low"}</span>
                              <span className="tabular-nums">{formatNumber(swing.price, 2)}</span>
                            </div>
                            <p className="mt-1 text-muted-foreground">Pivot {formatDate(swing.pivot_time)}</p>
                            <p className="text-muted-foreground">Confirmé {formatDate(swing.confirmed_at)}</p>
                            <p className="mt-1 text-muted-foreground">Amplitude {formatNumber(swing.amplitude_pct, 2)} % · {formatNumber(swing.amplitude_atr, 2)} ATR</p>
                          </div>
                        ))}
                      </div>
                    ) : null}
                  </details>
                  <div className="flex gap-2">
                    <Button type="button" size="sm" variant="outline" className="flex-1" onClick={resetDisplay}>Vue par défaut</Button>
                    <Button type="button" size="sm" variant="outline" className="flex-1" onClick={hideAllIndicators}>Masquer</Button>
                  </div>
                  {CONTROL_GROUPS.map((group) => {
                    const configs = seriesForGroup(group.id);
                    const activeCount = configs.filter((config) => enabledSeries.has(config.key)).length;
                    return (
                      <details key={group.id} open={group.id === "trend"} className="rounded-lg border bg-background/60 p-3">
                        <summary className="cursor-pointer select-none text-sm font-medium">
                          {group.label} <span className="text-xs text-muted-foreground">({activeCount}/{configs.length})</span>
                        </summary>
                        <p className="mt-1 text-xs text-muted-foreground">{group.description}</p>
                        <div className="mt-3 flex flex-wrap gap-1.5">
                          {configs.map((config) => {
                            const definition = indicatorDefinitionByKey.get(config.key);
                            const label = definition?.label ?? FALLBACK_LABELS[config.key] ?? config.key;
                            return <Toggle key={config.key} label={label} active={enabledSeries.has(config.key)} title={definition?.description} onClick={() => toggleSeries(config.key)} />;
                          })}
                        </div>
                        <div className="mt-2 flex gap-1">
                          <Button type="button" size="sm" variant="ghost" onClick={() => setGroupSeries(group.id, true)}>Tous</Button>
                          <Button type="button" size="sm" variant="ghost" onClick={() => setGroupSeries(group.id, false)}>Aucun</Button>
                        </div>
                      </details>
                    );
                  })}
                </div>
              ) : null}

              {leftTool === "markers" ? (
                <div className="space-y-3">
                  <div className="flex items-center justify-between rounded-lg border bg-background/60 p-3">
                    <div>
                      <p className="text-sm font-medium">Événements</p>
                      <p className="text-xs text-muted-foreground">Markers techniques contextuels</p>
                    </div>
                    <Toggle label={showEvents ? "ON" : "OFF"} active={showEvents} onClick={() => setShowEvents((value) => !value)} />
                  </div>
                  {availableMarkerDefinitions.length > 0 ? (
                    <div className="flex gap-2">
                      <Button type="button" size="sm" variant="outline" className="flex-1" onClick={() => setAvailableMarkers(true)}>Tous</Button>
                      <Button type="button" size="sm" variant="outline" className="flex-1" onClick={() => setAvailableMarkers(false)}>Aucun</Button>
                    </div>
                  ) : null}
                  {markerFamilies.map(([family, definitions]) => (
                    <details key={family} className="rounded-lg border bg-background/60 p-3">
                      <summary className="cursor-pointer text-sm font-medium">{family}</summary>
                      <div className="mt-3 flex flex-wrap gap-1.5">
                        {definitions.map((definition) => (
                          <Toggle key={definition.event_type} label={definition.marker_text} title={definition.label} active={enabledMarkerTypes.has(definition.event_type)} onClick={() => toggleMarker(definition.event_type)} />
                        ))}
                      </div>
                    </details>
                  ))}
                  {markerFamilies.length === 0 ? <p className="text-xs text-muted-foreground">Active un indicateur associé pour rendre ses markers disponibles.</p> : null}
                </div>
              ) : null}

              {leftTool === "patterns" ? (
                <div className="space-y-3">
                  <div className="rounded-lg border bg-background/60 p-3">
                    <div className="flex flex-wrap gap-1.5">
                      <Toggle label="Overlays" active={showPatterns} onClick={() => setShowPatterns((value) => !value)} />
                      <Toggle label="Markers" active={showPatternMarkers} onClick={() => setShowPatternMarkers((value) => !value)} />
                      <Toggle label="Pivots" active={showPivots} onClick={() => setShowPivots((value) => !value)} />
                    </div>
                    <div className="mt-3">
                      <div className="flex items-center justify-between text-xs"><span>Qualité minimale</span><span className="font-medium">{minPatternQuality}/100</span></div>
                      <input className="mt-2 w-full accent-foreground" type="range" min="0" max="100" step="5" value={minPatternQuality} onChange={(event) => { setSelectedPatternKey(null); setMinPatternQuality(Number(event.currentTarget.value)); }} />
                    </div>
                  </div>
                  {patternFamilies.map(([family, definitions]) => (
                    <details key={family} className="rounded-lg border bg-background/60 p-3">
                      <summary className="cursor-pointer text-sm font-medium">{family}</summary>
                      <div className="mt-3 flex flex-wrap gap-1.5">
                        {definitions.map((definition) => <Toggle key={definition.pattern_type} label={definition.label} title={definition.description} active={enabledPatternTypes.has(definition.pattern_type)} onClick={() => { setSelectedPatternKey(null); togglePatternType(definition.pattern_type); }} />)}
                      </div>
                    </details>
                  ))}
                  <div className="flex flex-wrap gap-1.5">
                    {(Object.entries(PATTERN_STATUS_LABELS) as Array<[ChartPatternStatus, string]>).map(([statusName, label]) => <Toggle key={statusName} label={label} active={enabledPatternStatuses.has(statusName)} onClick={() => { setSelectedPatternKey(null); togglePatternStatus(statusName); }} />)}
                  </div>
                  <div className="space-y-2">
                    <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Figures filtrées</p>
                    {patternList.slice(0, 12).map((pattern) => (
                      <button key={pattern.pattern_key} type="button" className={`w-full rounded-md border p-2 text-left text-xs ${selectedPatternKey === pattern.pattern_key ? "bg-muted" : "bg-background/60 hover:bg-muted/40"}`} onClick={() => { setSelectedCalibrationCandidate(null); setCalibrationFocusRange(null); setSelectedPatternKey((current) => current === pattern.pattern_key ? null : pattern.pattern_key); }}>
                        <div className="flex items-center justify-between gap-2"><span className="truncate font-medium">{pattern.label}</span><span>Q {formatNumber(patternQuality(pattern), 0)}</span></div>
                        <p className="mt-1 text-[11px] text-muted-foreground">{PATTERN_STATUS_LABELS[pattern.status]} · {formatDate(pattern.detected_at)}</p>
                      </button>
                    ))}
                  </div>
                  {selectedPattern ? (
                    <div className="rounded-lg border bg-background/60 p-3 text-xs">
                      <div className="flex items-center justify-between gap-2"><span className="font-medium">{selectedPattern.label}</span><Button type="button" size="sm" variant="ghost" onClick={() => setSelectedPatternKey(null)}>Fermer</Button></div>
                      <p className="mt-1 text-muted-foreground">Tendance préalable : {patternPriorTrend(selectedPattern)}</p>
                      <div className="mt-2 space-y-1">
                        {patternMetricEntries(selectedPattern).slice(0, 6).map(([label, value]) => <div key={label} className="flex justify-between gap-2"><span className="text-muted-foreground">{label}</span><span className="font-medium tabular-nums">{String(value)}</span></div>)}
                      </div>
                    </div>
                  ) : null}
                </div>
              ) : null}

              {leftTool === "explorer" ? (
                <div className="space-y-3">
                  <div className="rounded-lg border bg-background/60 p-3 text-sm">
                    <p className="font-medium">Context Explorer</p>
                    <p className="mt-1 text-xs text-muted-foreground">La bibliothèque, les révisions et les comparaisons sont affichées dans le panneau inférieur pour ne jamais masquer le chart.</p>
                  </div>
                  <Button type="button" className="w-full" onClick={() => setBottomTab("explorer")}>Ouvrir l&apos;explorer</Button>
                  <Button type="button" variant="outline" className="w-full" onClick={handleNewAnalysisDraft}>Nouveau brouillon</Button>
                </div>
              ) : null}
                </div>
              </>
            )}
            {!leftCollapsed ? <ResizeHandle axis="x" side="end" onPointerDown={(event) => beginResize("left", event)} /> : null}
          </aside>

          <section className="order-1 min-h-[560px] overflow-hidden rounded-xl border bg-background xl:order-none xl:col-start-2 xl:row-start-1 xl:min-h-0 xl:rounded-none xl:border-t-0 xl:border-l-0">
            <div className="flex h-full min-h-0 flex-col">
              <div className="shrink-0 border-b px-3 py-2">
                <div className="flex flex-col gap-2 lg:flex-row lg:items-center lg:justify-between">
                  <div className="flex min-w-0 flex-wrap items-center gap-x-3 gap-y-1 text-sm">
                    <span className="font-semibold">{appConfig.symbol} · {timeframe ?? "—"}</span>
                    <Metric label="O" value={formatPrice(displayCandle?.open)} />
                    <Metric label="H" value={formatPrice(displayCandle?.high)} />
                    <Metric label="L" value={formatPrice(displayCandle?.low)} />
                    <Metric label="C" value={formatPrice(displayCandle?.close)} />
                    <Metric label="Vol" value={formatCompact(displayCandle?.volume)} />
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    <Button type="button" size="sm" variant="outline" onClick={() => setLeftTool("indicators")}>Indicateurs</Button>
                    <Button type="button" size="sm" variant={showZigZag ? "default" : "outline"} onClick={() => setShowZigZag((value) => !value)}>ZigZag</Button>
                    <Button type="button" size="sm" variant={showPatterns ? "default" : "outline"} onClick={() => setShowPatterns((value) => !value)}>Patterns</Button>
                    <Button type="button" size="sm" variant={showEvents ? "default" : "outline"} onClick={() => setShowEvents((value) => !value)}>Events</Button>
                    <Button type="button" size="sm" variant={bottomTab === "calibration" ? "default" : "outline"} onClick={() => { setBottomTab("calibration"); setBottomCollapsed(false); }}>Calibration</Button>
                    <Button type="button" size="sm" variant="outline" onClick={() => setBottomTab("explorer")}>Explorer</Button>
                  </div>
                </div>
              </div>

              {error ? <div className="shrink-0 border-b border-destructive/40 bg-destructive/5 px-3 py-2 text-sm text-destructive">{error}</div> : null}
              {!loading && candles.length > 0 && analysisStatus?.indicator_snapshots === 0 ? <div className="shrink-0 border-b bg-muted/20 px-3 py-2 text-xs text-muted-foreground">Indicateurs absents pour {timeframe}. Lance <code>make analysis-build TIMEFRAME={timeframe}</code>.</div> : null}

              <div className="min-h-0 flex-1 overflow-auto bg-muted/[0.02] p-2">
                {loading ? (
                  <div className="flex h-full min-h-[480px] items-center justify-center text-sm text-muted-foreground">Chargement des données marché et analytiques…</div>
                ) : candles.length === 0 ? (
                  <div className="flex h-full min-h-[420px] items-center justify-center p-6 text-center text-sm text-muted-foreground">Aucune bougie disponible pour {timeframe ?? "ce timeframe"}.</div>
                ) : (
                  <TradingViewChart
                    key={timeframe ?? "market-chart"}
                    timeframe={timeframe ?? ""}
                    candles={candles}
                    indicators={indicators}
                    events={visibleEvents}
                    patterns={visiblePatterns}
                    pivots={selectedPattern ? selectedPatternPivots : pivots}
                    patternTransitions={visiblePatternTransitions}
                    zigzagSwings={zigzagSwings}
                    selectedPattern={selectedPattern}
                    calibrationCandidate={selectedCalibrationCandidate}
                    calibrationFocusRange={calibrationFocusRange}
                    enabledSeries={enabledSeries}
                    showEvents={showEvents}
                    showPatterns={showPatterns}
                    showPatternMarkers={showPatternMarkers}
                    showPivots={showPivots}
                    showZigZag={showZigZag}
                    showZigZagLabels={showZigZagLabels}
                    showZigZagPivots={showZigZagPivots}
                    focusTime={focusAnchorTime}
                    onHoverCandle={setHoveredCandle}
                    compact
                  />
                )}
              </div>

              <div className="shrink-0 border-t px-3 py-2 text-[11px] text-muted-foreground">
                <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                  <span>{candles.length.toLocaleString("fr-FR")} bougies</span>
                  <span>{enabledSeries.size.toLocaleString("fr-FR")} séries</span>
                  <span>{visibleEvents.length.toLocaleString("fr-FR")} markers</span>
                  <span>{visiblePatterns.length.toLocaleString("fr-FR")} patterns</span>
                  <span>{zigzagSwings.length.toLocaleString("fr-FR")} swings ZigZag</span>
                  <span>{loadedSynthetic.toLocaleString("fr-FR")} proxy</span>
                  <span>{formatDate(displayCandle?.open_time)}</span>
                  <span>{displayCandle?.provenance === "synthetic_proxy" ? `proxy ${displayCandle.source_symbol ?? ""}`.trim() : "native"}</span>
                </div>
              </div>
            </div>
          </section>

          <aside className="relative order-3 min-h-[620px] overflow-hidden rounded-xl border bg-background xl:order-none xl:col-start-3 xl:row-start-1 xl:row-span-2 xl:min-h-0 xl:rounded-none xl:border-y-0 xl:border-r-0 xl:border-l-0">
            {rightCollapsed ? (
              <div className="flex h-full min-h-0 flex-col items-center gap-3 py-2">
                <Button type="button" size="sm" variant="ghost" className="h-8 w-8 p-0" onClick={() => setRightCollapsed(false)} title="Déployer le panneau de contrôle · Alt+2">«</Button>
                <button type="button" className="rounded-md border px-2 py-3 text-[11px] font-medium [writing-mode:vertical-rl]" onClick={() => setRightCollapsed(false)} title="Déployer le panneau de contrôle">Analyse</button>
              </div>
            ) : (
              <>
                <div className="flex h-full min-h-0 flex-col">
                  <div className="flex shrink-0 items-center justify-end border-b px-2 py-1">
                    <Button type="button" size="sm" variant="ghost" className="h-7 w-8 p-0" onClick={() => setRightCollapsed(true)} title="Replier le panneau de contrôle · Alt+2">»</Button>
                  </div>
                  <div className="min-h-0 flex-1 overflow-hidden">
                    {timeframe ? (
                      <ForwardAnalysisPanel
                        key={`${timeframe}:${loadedDefinition?.definition_key ?? "draft"}:${loadedDefinition?.revision ?? 0}:${loadedDefinitionToken}`}
                        timeframe={timeframe}
                        indicatorRegistry={indicatorRegistry}
                        eventRegistry={eventRegistry}
                        patternRegistry={patternRegistry}
                        initialDefinition={loadedDefinition}
                        variant="sidebar"
                        onResultChange={(result) => {
                          setForwardResult(result);
                          setBottomTab("results");
                          setBottomCollapsed(false);
                        }}
                      />
                    ) : null}
                  </div>
                </div>
                <ResizeHandle axis="x" side="start" onPointerDown={(event) => beginResize("right", event)} />
              </>
            )}
          </aside>

          <section className="relative order-4 min-h-[300px] overflow-hidden rounded-xl border bg-background xl:order-none xl:col-start-2 xl:row-start-2 xl:min-h-0 xl:rounded-none xl:border-b-0 xl:border-l-0">
            {!bottomCollapsed ? <ResizeHandle axis="y" side="start" onPointerDown={(event) => beginResize("bottom", event)} /> : null}
            <div className="flex h-full min-h-0 flex-col">
              <div className="flex shrink-0 items-center justify-between border-b px-2 pt-1">
                <div className="flex min-w-0 gap-1 overflow-x-auto">
                  <BottomTabButton label="Résultats" active={bottomTab === "results"} onClick={() => { setBottomTab("results"); setBottomCollapsed(false); }} />
                  <BottomTabButton label="Occurrences" active={bottomTab === "occurrences"} onClick={() => { setBottomTab("occurrences"); setBottomCollapsed(false); }} />
                  <BottomTabButton label="Calibration" active={bottomTab === "calibration"} onClick={() => { setBottomTab("calibration"); setBottomCollapsed(false); }} />
                  <BottomTabButton label="Bibliothèque / comparaison" active={bottomTab === "explorer"} onClick={() => { setBottomTab("explorer"); setBottomCollapsed(false); }} />
                </div>
                <div className="flex shrink-0 items-center gap-2 pl-2">
                  <span className="hidden text-[11px] text-muted-foreground 2xl:inline">Alt+1 / 2 / 3 · replier · Alt+0 · reset</span>
                  <Button type="button" size="sm" variant="ghost" className="h-7 w-8 p-0" onClick={() => setBottomCollapsed((value) => !value)} title="Replier/déployer le panneau inférieur · Alt+3">{bottomCollapsed ? "⌃" : "⌄"}</Button>
                </div>
              </div>
              {!bottomCollapsed ? (
                <div className="min-h-0 flex-1 overflow-auto p-2">
                  {bottomTab === "results" ? <ForwardAnalysisResultsPanel result={forwardResult} view="summary" /> : null}
                  {bottomTab === "occurrences" ? <ForwardAnalysisResultsPanel result={forwardResult} view="occurrences" /> : null}
                  {bottomTab === "calibration" && timeframe ? (
                    <PatternCalibrationPanel
                      key={`calibration:${timeframe}`}
                      timeframe={timeframe}
                      patternRegistry={patternRegistry}
                      selectedCandidate={selectedCalibrationCandidate}
                      onSelectCandidate={handleSelectCalibrationCandidate}
                      onFocusCandidate={(candidate) => void handleFocusCalibrationCandidate(candidate)}
                    />
                  ) : null}
                  {bottomTab === "explorer" && timeframe ? (
                    <ContextExplorerPanel
                      key={`explorer:${timeframe}`}
                      timeframe={timeframe}
                      onLoadRevision={handleLoadAnalysisRevision}
                      onNewDraft={handleNewAnalysisDraft}
                      onFocusOccurrence={(anchorTime) => void handleFocusAnalysisOccurrence(anchorTime)}
                    />
                  ) : null}
                </div>
              ) : null}
            </div>
          </section>
        </div>
      </div>
    </main>
  );
}


function ResizeHandle({
  axis,
  side,
  onPointerDown,
}: {
  axis: "x" | "y";
  side: "start" | "end";
  onPointerDown: (event: ReactPointerEvent<HTMLDivElement>) => void;
}) {
  const position =
    axis === "x"
      ? side === "start"
        ? "-left-1 top-0 h-full w-2 cursor-col-resize"
        : "-right-1 top-0 h-full w-2 cursor-col-resize"
      : side === "start"
        ? "-top-1 left-0 h-2 w-full cursor-row-resize"
        : "-bottom-1 left-0 h-2 w-full cursor-row-resize";

  return (
    <div
      role="separator"
      aria-orientation={axis === "x" ? "vertical" : "horizontal"}
      className={`absolute z-40 hidden touch-none select-none xl:block ${position}`}
      onPointerDown={onPointerDown}
    >
      <div className={`absolute bg-border/70 transition hover:bg-foreground/30 ${axis === "x" ? "left-1/2 top-0 h-full w-px -translate-x-1/2" : "left-0 top-1/2 h-px w-full -translate-y-1/2"}`} />
    </div>
  );
}

function SidebarRailButton({
  label,
  title,
  active,
  onClick,
}: {
  label: string;
  title: string;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      className={`flex h-9 w-9 items-center justify-center rounded-md border text-[11px] font-semibold transition ${
        active ? "border-foreground/20 bg-background shadow-sm" : "border-transparent text-muted-foreground hover:border-border hover:bg-background/60 hover:text-foreground"
      }`}
      onClick={onClick}
      title={title}
      aria-label={title}
    >
      {label}
    </button>
  );
}

function SidebarNavButton({ label, active, onClick }: { label: string; active: boolean; onClick: () => void }) {
  return (
    <button
      type="button"
      className={`w-full rounded-lg border px-3 py-2 text-left text-sm transition ${
        active ? "border-foreground/20 bg-background font-medium shadow-sm" : "border-transparent text-muted-foreground hover:border-border hover:bg-background/60 hover:text-foreground"
      }`}
      onClick={onClick}
    >
      {label}
    </button>
  );
}

function BottomTabButton({ label, active, onClick }: { label: string; active: boolean; onClick: () => void }) {
  return (
    <button
      type="button"
      className={`border-b-2 px-3 py-2 text-sm transition ${
        active ? "border-foreground font-medium text-foreground" : "border-transparent text-muted-foreground hover:text-foreground"
      }`}
      onClick={onClick}
    >
      {label}
    </button>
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

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <span>
      <span className="mr-1 text-xs text-muted-foreground">{label}</span>
      <span className="font-medium tabular-nums">{value}</span>
    </span>
  );
}
