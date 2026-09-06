"use client";

import {
  CandlestickSeries,
  ColorType,
  createChart,
  createSeriesMarkers,
  CrosshairMode,
  HistogramSeries,
  LineSeries,
  LineStyle,
  type CandlestickData,
  type HistogramData,
  type IChartApi,
  type ISeriesApi,
  type ISeriesMarkersPluginApi,
  type LineData,
  type SeriesMarker,
  type Time,
  type UTCTimestamp,
} from "lightweight-charts";
import { useEffect, useMemo, useRef } from "react";

import {
  INDICATOR_UI,
  INDICATOR_UI_BY_KEY,
  PANE_ORDER,
} from "@/lib/analysis/indicator-ui";
import type { IndicatorSnapshot, TechnicalEvent } from "@/lib/analysis/types";
import type { MarketCandle } from "@/lib/market/types";
import type { PatternCalibrationCandidate } from "@/lib/pattern-calibration/types";
import { PATTERN_STATUS_COLORS } from "@/lib/patterns/pattern-ui";
import type { ChartPattern, PatternPivot, PatternTransition } from "@/lib/patterns/types";
import { labelZigZagSwings } from "@/lib/zigzag/structure";
import type { ZigZagSwing } from "@/lib/zigzag/types";

type TradingViewChartProps = {
  candles: MarketCandle[];
  indicators: IndicatorSnapshot[];
  events: TechnicalEvent[];
  patterns: ChartPattern[];
  pivots: PatternPivot[];
  patternTransitions: PatternTransition[];
  zigzagSwings: ZigZagSwing[];
  selectedPattern: ChartPattern | null;
  calibrationCandidate: PatternCalibrationCandidate | null;
  calibrationFocusRange?: { from: string; to: string } | null;
  timeframe: string;
  enabledSeries: ReadonlySet<string>;
  showEvents: boolean;
  showPatterns: boolean;
  showPatternMarkers: boolean;
  showPivots: boolean;
  showZigZag: boolean;
  showZigZagLabels: boolean;
  showZigZagPivots: boolean;
  focusTime?: string | null;
  onHoverCandle?: (candle: MarketCandle | null) => void;
  compact?: boolean;
};

type ChartBundle = {
  chart: IChartApi;
  candleSeries: ISeriesApi<"Candlestick">;
  lineSeries: Map<string, ISeriesApi<"Line">>;
  histogramSeries: Map<string, ISeriesApi<"Histogram">>;
  rawVolumeSeries: ISeriesApi<"Histogram"> | null;
  markerApi: ISeriesMarkersPluginApi<Time> | null;
  patternSeries: ISeriesApi<"Line">[];
  zigzagSeries: ISeriesApi<"Line"> | null;
  calibrationSeries: ISeriesApi<"Line"> | null;
  showZigZagLabels: boolean;
  showZigZagPivots: boolean;
};

type ChartDataRef = {
  candles: MarketCandle[];
  indicators: IndicatorSnapshot[];
  events: TechnicalEvent[];
  patterns: ChartPattern[];
  pivots: PatternPivot[];
  patternTransitions: PatternTransition[];
  zigzagSwings: ZigZagSwing[];
  calibrationCandidate: PatternCalibrationCandidate | null;
};

type VisibleRange = ReturnType<ReturnType<IChartApi["timeScale"]>["getVisibleRange"]>;

function toTimestamp(value: string): UTCTimestamp {
  return Math.floor(Date.parse(value) / 1000) as UTCTimestamp;
}

function lineData(
  snapshots: IndicatorSnapshot[],
  key: string,
): LineData<UTCTimestamp>[] {
  return snapshots.flatMap((snapshot) => {
    const value = snapshot.values[key];
    return value == null
      ? []
      : [{ time: toTimestamp(snapshot.open_time), value } satisfies LineData<UTCTimestamp>];
  });
}

function histogramData(
  snapshots: IndicatorSnapshot[],
  key: string,
  positiveColor: string,
  negativeColor: string,
): HistogramData<UTCTimestamp>[] {
  return snapshots.flatMap((snapshot) => {
    const value = snapshot.values[key];
    if (value == null) return [];
    return [
      {
        time: toTimestamp(snapshot.open_time),
        value,
        color: value >= 0 ? positiveColor : negativeColor,
      } satisfies HistogramData<UTCTimestamp>,
    ];
  });
}

function volumeData(candles: MarketCandle[]): HistogramData<UTCTimestamp>[] {
  return candles.map((candle) => ({
    time: toTimestamp(candle.open_time),
    value: Number(candle.volume),
    color:
      Number(candle.close) >= Number(candle.open)
        ? "rgba(34, 197, 94, 0.35)"
        : "rgba(239, 68, 68, 0.35)",
  }));
}

function markerColor(direction: TechnicalEvent["direction"]): string {
  if (direction === "up") return "#22c55e";
  if (direction === "down") return "#ef4444";
  return "#eab308";
}

function paneReferences(pane: string): readonly { price: number; title: string }[] {
  if (pane === "rsi") return [{ price: 30, title: "30" }, { price: 50, title: "50" }, { price: 70, title: "70" }];
  if (pane === "stoch-rsi") return [{ price: 20, title: "20" }, { price: 80, title: "80" }];
  if (pane === "roc" || pane === "macd" || pane === "cmf") return [{ price: 0, title: "0" }];
  if (pane === "adx") return [{ price: 25, title: "25" }];
  if (pane === "mfi") return [{ price: 20, title: "20" }, { price: 80, title: "80" }];
  if (pane === "volume-ratio") return [{ price: 1, title: "1×" }, { price: 1.5, title: "1.5×" }];
  return [];
}

function addReferences(series: ISeriesApi<"Line"> | ISeriesApi<"Histogram">, pane: string) {
  for (const reference of paneReferences(pane)) {
    series.createPriceLine({
      price: reference.price,
      color: "rgba(161, 161, 170, 0.38)",
      lineWidth: 1,
      axisLabelVisible: true,
      title: reference.title,
    });
  }
}

function hydrateBundle(
  bundle: ChartBundle,
  data: ChartDataRef,
  preferredVisibleRange: VisibleRange = null,
) {
  const candleData: CandlestickData<UTCTimestamp>[] = data.candles.map((candle) => ({
    time: toTimestamp(candle.open_time),
    open: Number(candle.open),
    high: Number(candle.high),
    low: Number(candle.low),
    close: Number(candle.close),
  }));

  const timeScale = bundle.chart.timeScale();
  const previousVisibleRange = preferredVisibleRange ?? timeScale.getVisibleRange();

  bundle.candleSeries.setData(candleData);
  bundle.rawVolumeSeries?.setData(volumeData(data.candles));
  bundle.zigzagSeries?.setData(
    data.zigzagSwings.map((swing) => ({
      time: toTimestamp(swing.pivot_time),
      value: swing.price,
    } satisfies LineData<UTCTimestamp>)),
  );

  for (const [key, series] of bundle.lineSeries) {
    series.setData(lineData(data.indicators, key));
  }

  for (const [key, series] of bundle.histogramSeries) {
    const config = INDICATOR_UI_BY_KEY.get(key);
    series.setData(
      histogramData(
        data.indicators,
        key,
        config?.histogramPositiveColor ?? "rgba(34, 197, 94, 0.55)",
        config?.histogramNegativeColor ?? "rgba(239, 68, 68, 0.55)",
      ),
    );
  }

  if (bundle.markerApi) {
    const eventMarkers: SeriesMarker<Time>[] = data.events.map((event) => ({
      time: toTimestamp(event.open_time),
      position: event.marker_position,
      shape: event.marker_shape,
      color: markerColor(event.direction),
      text: event.marker_text,
    }));
    const transitionMarkers: SeriesMarker<Time>[] = data.patternTransitions.map((transition) => ({
      time: toTimestamp(transition.occurred_at),
      position: transition.status === "confirmed" ? "belowBar" : "aboveBar",
      shape: "square",
      color: PATTERN_STATUS_COLORS[transition.status],
      text: `${transition.label} · ${transition.status}`,
    }));
    const pivotMarkers: SeriesMarker<Time>[] = data.pivots.map((pivot) => ({
      time: toTimestamp(pivot.pivot_time),
      position: pivot.kind === "high" ? "aboveBar" : "belowBar",
      shape: "circle",
      color: "#a1a1aa",
      text: pivot.kind === "high" ? "PH" : "PL",
    }));
    const zigzagMarkers: SeriesMarker<Time>[] = bundle.showZigZagLabels || bundle.showZigZagPivots
      ? labelZigZagSwings(data.zigzagSwings).map((swing) => ({
          time: toTimestamp(swing.pivot_time),
          position: swing.kind === "high" ? "aboveBar" : "belowBar",
          shape: "circle",
          color: swing.kind === "high" ? "#f59e0b" : "#38bdf8",
          text: bundle.showZigZagLabels
            ? swing.structure_label
            : swing.kind === "high" ? "ZH" : "ZL",
        }))
      : [];
    const calibrationMarkers: SeriesMarker<Time>[] = data.calibrationCandidate
      ? data.calibrationCandidate.points.map((point) => ({
          time: toTimestamp(point.time),
          position: point.kind === "high" ? "aboveBar" : "belowBar",
          shape: "circle",
          color: data.calibrationCandidate?.pivot_source === "p5_pivots" ? "#38bdf8" : "#f59e0b",
          text: point.kind === "high" ? "CH" : point.kind === "low" ? "CL" : "C",
        }))
      : [];
    const markers = [...eventMarkers, ...transitionMarkers, ...pivotMarkers, ...zigzagMarkers, ...calibrationMarkers].sort(
      (left, right) => Number(left.time) - Number(right.time),
    );
    bundle.markerApi.setMarkers(markers);
  }

  const panes = bundle.chart.panes();
  for (let index = 1; index < panes.length; index += 1) {
    panes[index]?.setHeight(145);
  }

  if (data.candles.length === 0) return;
  if (previousVisibleRange) timeScale.setVisibleRange(previousVisibleRange);
  else timeScale.fitContent();
}

export function TradingViewChart({
  candles,
  indicators,
  events,
  patterns,
  pivots,
  patternTransitions,
  zigzagSwings,
  selectedPattern,
  calibrationCandidate,
  calibrationFocusRange = null,
  timeframe,
  enabledSeries,
  showEvents,
  showPatterns,
  showPatternMarkers,
  showPivots,
  showZigZag,
  showZigZagLabels,
  showZigZagPivots,
  focusTime = null,
  onHoverCandle,
  compact = false,
}: TradingViewChartProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const bundleRef = useRef<ChartBundle | null>(null);
  const hoverCallbackRef = useRef(onHoverCandle);
  const candleByTimestampRef = useRef(new Map<UTCTimestamp, MarketCandle>());
  const dataRef = useRef<ChartDataRef>({ candles, indicators, events, patterns, pivots, patternTransitions, zigzagSwings, calibrationCandidate });
  const visibleRangeRef = useRef<VisibleRange>(null);

  const enabledSignature = useMemo(
    () => [...enabledSeries].sort().join("|"),
    [enabledSeries],
  );

  const activePaneNames = useMemo(() => {
    const required = new Set<string>();
    for (const key of enabledSeries) {
      const config = INDICATOR_UI_BY_KEY.get(key);
      if (config && config.pane !== "price") required.add(config.pane);
    }
    return PANE_ORDER.filter((pane) => required.has(pane));
  }, [enabledSeries]);

  const chartHeight = compact
    ? Math.max(520, 420 + activePaneNames.length * 120)
    : Math.max(760, 560 + activePaneNames.length * 150);

  useEffect(() => {
    dataRef.current = { candles, indicators, events, patterns, pivots, patternTransitions, zigzagSwings, calibrationCandidate };
  }, [calibrationCandidate, candles, events, indicators, patternTransitions, patterns, pivots, zigzagSwings]);

  useEffect(() => {
    hoverCallbackRef.current = onHoverCandle;
  }, [onHoverCandle]);

  useEffect(() => {
    candleByTimestampRef.current = new Map(
      candles.map((candle) => [toTimestamp(candle.open_time), candle]),
    );
  }, [candles]);

  useEffect(() => {
    if (!containerRef.current) return;

    const chart = createChart(containerRef.current, {
      autoSize: true,
      height: chartHeight,
      layout: {
        background: { type: ColorType.Solid, color: "#09090b" },
        textColor: "#a1a1aa",
        attributionLogo: true,
        panes: {
          separatorColor: "#27272a",
          separatorHoverColor: "#3f3f46",
          enableResize: true,
        },
      },
      grid: {
        vertLines: { color: "#18181b" },
        horzLines: { color: "#18181b" },
      },
      crosshair: { mode: CrosshairMode.Normal },
      rightPriceScale: { borderColor: "#27272a" },
      timeScale: {
        borderColor: "#27272a",
        timeVisible: true,
        secondsVisible: false,
        rightOffset: 8,
        barSpacing: 7,
        minBarSpacing: 2,
      },
    });

    const candleSeries = chart.addSeries(CandlestickSeries, {
      upColor: "#22c55e",
      downColor: "#ef4444",
      borderUpColor: "#22c55e",
      borderDownColor: "#ef4444",
      wickUpColor: "#22c55e",
      wickDownColor: "#ef4444",
      priceLineVisible: true,
      lastValueVisible: true,
    });

    const paneIndex = new Map<string, number>(
      activePaneNames.map((pane, index) => [pane, index + 1]),
    );
    const lineSeries = new Map<string, ISeriesApi<"Line">>();
    const histogramSeries = new Map<string, ISeriesApi<"Histogram">>();
    const referencedPanes = new Set<string>();
    let rawVolumeSeries: ISeriesApi<"Histogram"> | null = null;

    for (const config of INDICATOR_UI) {
      if (!enabledSeries.has(config.key)) continue;
      const targetPane = config.pane === "price" ? 0 : (paneIndex.get(config.pane) ?? 0);

      if (config.render === "raw-volume") {
        rawVolumeSeries = chart.addSeries(
          HistogramSeries,
          {
            priceFormat: { type: "volume" },
            priceLineVisible: false,
            lastValueVisible: false,
          },
          targetPane,
        );
        continue;
      }

      if (config.render === "histogram") {
        const series = chart.addSeries(
          HistogramSeries,
          {
            color: config.color,
            priceLineVisible: false,
            lastValueVisible: true,
          },
          targetPane,
        );
        histogramSeries.set(config.key, series);
        if (config.pane !== "price" && !referencedPanes.has(config.pane)) {
          addReferences(series, config.pane);
          referencedPanes.add(config.pane);
        }
        continue;
      }

      const lineOptions = {
        color: config.color,
        lineWidth: config.lineWidth ?? (1 as const),
        priceLineVisible: false,
        lastValueVisible: true,
        ...(config.pane === "volume" ? { priceFormat: { type: "volume" as const } } : {}),
      };
      const series = chart.addSeries(LineSeries, lineOptions, targetPane);
      lineSeries.set(config.key, series);
      if (config.pane !== "price" && !referencedPanes.has(config.pane)) {
        addReferences(series, config.pane);
        referencedPanes.add(config.pane);
      }
    }

    const patternSeries: ISeriesApi<"Line">[] = [];
    if (showPatterns) {
      for (const pattern of patterns) {
        const isSelected = selectedPattern?.pattern_key === pattern.pattern_key;
        for (const segment of pattern.segments) {
          const series = chart.addSeries(LineSeries, {
            color: PATTERN_STATUS_COLORS[pattern.status],
            lineWidth: isSelected ? 4 : 2,
            lineStyle: pattern.status === "forming" ? LineStyle.Dashed : LineStyle.Solid,
            priceLineVisible: false,
            lastValueVisible: false,
            title: isSelected ? pattern.label : "",
          });
          series.setData([
            { time: toTimestamp(segment.time1), value: segment.price1 },
            { time: toTimestamp(segment.time2), value: segment.price2 },
          ]);
          patternSeries.push(series);
        }
      }
    }

    const zigzagSeries = showZigZag
      ? chart.addSeries(LineSeries, {
          color: "#f4f4f5",
          lineWidth: 2,
          lineStyle: LineStyle.Solid,
          priceLineVisible: false,
          lastValueVisible: false,
          title: "ZigZag ATR",
        })
      : null;

    const calibrationSeries = calibrationCandidate
      ? chart.addSeries(LineSeries, {
          color: calibrationCandidate.pivot_source === "p5_pivots" ? "#38bdf8" : "#f59e0b",
          lineWidth: 4,
          lineStyle: calibrationCandidate.accepted ? LineStyle.Solid : LineStyle.Dashed,
          priceLineVisible: false,
          lastValueVisible: false,
          title: `${calibrationCandidate.pivot_source === "p5_pivots" ? "P5" : "ZigZag"} · ${calibrationCandidate.pattern_type}`,
        })
      : null;
    calibrationSeries?.setData(
      calibrationCandidate?.points.map((point) => ({
        time: toTimestamp(point.time),
        value: point.price,
      })) ?? [],
    );

    const markerApi = showEvents || showPatternMarkers || showPivots || selectedPattern || calibrationCandidate || (showZigZag && (showZigZagLabels || showZigZagPivots))
      ? createSeriesMarkers(candleSeries, [])
      : null;

    chart.subscribeCrosshairMove((param) => {
      if (typeof param.time !== "number") {
        hoverCallbackRef.current?.(null);
        return;
      }
      hoverCallbackRef.current?.(
        candleByTimestampRef.current.get(param.time as UTCTimestamp) ?? null,
      );
    });

    const bundle: ChartBundle = {
      chart,
      candleSeries,
      lineSeries,
      histogramSeries,
      rawVolumeSeries,
      markerApi,
      patternSeries,
      zigzagSeries,
      calibrationSeries,
      showZigZagLabels,
      showZigZagPivots,
    };
    bundleRef.current = bundle;

    // Important: hydrate immediately after chart reconfiguration. This prevents
    // the empty/black chart that previously appeared after toggling indicators.
    hydrateBundle(
      bundle,
      {
        ...dataRef.current,
        pivots: selectedPattern
          ? dataRef.current.pivots
          : showPivots
            ? dataRef.current.pivots
            : [],
        patternTransitions: showPatternMarkers
          ? dataRef.current.patternTransitions
          : [],
        zigzagSwings: showZigZag ? dataRef.current.zigzagSwings : [],
        calibrationCandidate: dataRef.current.calibrationCandidate,
      },
      visibleRangeRef.current,
    );

    return () => {
      visibleRangeRef.current = chart.timeScale().getVisibleRange();
      bundleRef.current = null;
      chart.remove();
    };
  }, [
    activePaneNames,
    calibrationCandidate,
    chartHeight,
    enabledSeries,
    enabledSignature,
    patterns,
    selectedPattern,
    showEvents,
    showPatternMarkers,
    showPatterns,
    showPivots,
    showZigZag,
    showZigZagLabels,
    showZigZagPivots,
    timeframe,
  ]);

  useEffect(() => {
    const bundle = bundleRef.current;
    if (!bundle) return;
    hydrateBundle(bundle, {
      candles,
      indicators,
      events,
      patterns,
      pivots: selectedPattern ? pivots : showPivots ? pivots : [],
      patternTransitions: showPatternMarkers ? patternTransitions : [],
      zigzagSwings: showZigZag ? zigzagSwings : [],
      calibrationCandidate,
    });
  }, [
    calibrationCandidate,
    candles,
    events,
    indicators,
    patternTransitions,
    patterns,
    pivots,
    selectedPattern,
    showPatternMarkers,
    showPivots,
    showZigZag,
    showZigZagLabels,
    showZigZagPivots,
    zigzagSwings,
  ]);

  useEffect(() => {
    if (!selectedPattern) return;
    const bundle = bundleRef.current;
    if (!bundle) return;

    const from = toTimestamp(selectedPattern.start_time);
    const to = toTimestamp(selectedPattern.end_time);
    const duration = Math.max(60, Number(to) - Number(from));
    const padding = Math.max(60, Math.round(duration * 0.25));
    bundle.chart.timeScale().setVisibleRange({
      from: (Number(from) - padding) as UTCTimestamp,
      to: (Number(to) + padding) as UTCTimestamp,
    });
  }, [selectedPattern]);

  useEffect(() => {
    if (!calibrationFocusRange) return;
    const bundle = bundleRef.current;
    if (!bundle) return;

    const from = toTimestamp(calibrationFocusRange.from);
    const to = toTimestamp(calibrationFocusRange.to);
    const duration = Math.max(60, Number(to) - Number(from));
    const padding = Math.max(60, Math.round(duration * 0.25));
    bundle.chart.timeScale().setVisibleRange({
      from: (Number(from) - padding) as UTCTimestamp,
      to: (Number(to) + padding) as UTCTimestamp,
    });
  }, [calibrationFocusRange]);

  useEffect(() => {
    const bundle = bundleRef.current;
    if (!bundle || !focusTime || candles.length === 0) return;
    const target = Date.parse(focusTime);
    if (!Number.isFinite(target)) return;
    let nearestIndex = 0;
    let nearestDistance = Number.POSITIVE_INFINITY;
    candles.forEach((candle, index) => {
      const distance = Math.abs(Date.parse(candle.open_time) - target);
      if (distance < nearestDistance) {
        nearestDistance = distance;
        nearestIndex = index;
      }
    });
    const fromCandle = candles[Math.max(0, nearestIndex - 35)];
    const toCandle = candles[Math.min(candles.length - 1, nearestIndex + 35)];
    if (!fromCandle || !toCandle) return;
    bundle.chart.timeScale().setVisibleRange({
      from: toTimestamp(fromCandle.open_time),
      to: toTimestamp(toCandle.open_time),
    });
  }, [candles, focusTime]);

  return (
    <div
      ref={containerRef}
      className={compact ? "min-h-[420px] w-full" : "min-h-[520px] w-full"}
      style={{ height: `${chartHeight}px` }}
      aria-label={`Graphique TradingView Lightweight Charts BTCUSDC ${timeframe}`}
    />
  );
}
