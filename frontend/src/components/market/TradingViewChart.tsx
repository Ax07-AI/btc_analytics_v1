"use client";

import {
  CandlestickSeries,
  ColorType,
  createChart,
  createSeriesMarkers,
  CrosshairMode,
  HistogramSeries,
  LineSeries,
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
import { useEffect, useRef } from "react";

import type { IndicatorSnapshot, TechnicalEvent } from "@/lib/analysis/types";
import type { MarketCandle } from "@/lib/market/types";

export type ChartDisplayOptions = {
  ema20: boolean;
  ema50: boolean;
  ema200: boolean;
  bollinger: boolean;
  donchian: boolean;
  rsi: boolean;
  macd: boolean;
  events: boolean;
};

type TradingViewChartProps = {
  candles: MarketCandle[];
  indicators: IndicatorSnapshot[];
  events: TechnicalEvent[];
  timeframe: string;
  display: ChartDisplayOptions;
  onHoverCandle?: (candle: MarketCandle | null) => void;
};

type ChartBundle = {
  chart: IChartApi;
  candleSeries: ISeriesApi<"Candlestick">;
  volumeSeries: ISeriesApi<"Histogram">;
  lines: Map<string, ISeriesApi<"Line">>;
  markerApi: ISeriesMarkersPluginApi<Time> | null;
};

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

function markerColor(direction: TechnicalEvent["direction"]): string {
  if (direction === "up") return "#22c55e";
  if (direction === "down") return "#ef4444";
  return "#eab308";
}

export function TradingViewChart({
  candles,
  indicators,
  events,
  timeframe,
  display,
  onHoverCandle,
}: TradingViewChartProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const bundleRef = useRef<ChartBundle | null>(null);
  const fittedRef = useRef(false);
  const hoverCallbackRef = useRef(onHoverCandle);
  const candleByTimestampRef = useRef(new Map<UTCTimestamp, MarketCandle>());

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
      height: 760,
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

    const volumeSeries = chart.addSeries(HistogramSeries, {
      priceFormat: { type: "volume" },
      priceScaleId: "",
      lastValueVisible: false,
      priceLineVisible: false,
    });
    volumeSeries.priceScale().applyOptions({
      scaleMargins: { top: 0.82, bottom: 0 },
    });

    const lines = new Map<string, ISeriesApi<"Line">>();
    const addPriceLine = (key: string, color: string, lineWidth: 1 | 2 = 1) => {
      lines.set(
        key,
        chart.addSeries(LineSeries, {
          color,
          lineWidth,
          priceLineVisible: false,
          lastValueVisible: true,
        }),
      );
    };

    if (display.ema20) addPriceLine("ema_20", "#38bdf8", 2);
    if (display.ema50) addPriceLine("ema_50", "#a78bfa", 2);
    if (display.ema200) addPriceLine("ema_200", "#f59e0b", 2);
    if (display.bollinger) {
      addPriceLine("bb_upper_20_2", "#71717a");
      addPriceLine("bb_mid_20_2", "#52525b");
      addPriceLine("bb_lower_20_2", "#71717a");
    }
    if (display.donchian) {
      addPriceLine("donchian_upper_20", "#14b8a6");
      addPriceLine("donchian_lower_20", "#14b8a6");
    }

    let nextPane = 1;
    if (display.rsi) {
      lines.set(
        "rsi_14",
        chart.addSeries(
          LineSeries,
          {
            color: "#22d3ee",
            lineWidth: 2,
            priceLineVisible: false,
            lastValueVisible: true,
          },
          nextPane,
        ),
      );
      nextPane += 1;
    }
    if (display.macd) {
      lines.set(
        "macd_12_26_9",
        chart.addSeries(
          LineSeries,
          {
            color: "#60a5fa",
            lineWidth: 2,
            priceLineVisible: false,
            lastValueVisible: true,
          },
          nextPane,
        ),
      );
      lines.set(
        "macd_signal_12_26_9",
        chart.addSeries(
          LineSeries,
          {
            color: "#f97316",
            lineWidth: 1,
            priceLineVisible: false,
            lastValueVisible: true,
          },
          nextPane,
        ),
      );
    }

    const markerApi = display.events ? createSeriesMarkers(candleSeries, []) : null;

    chart.subscribeCrosshairMove((param) => {
      if (typeof param.time !== "number") {
        hoverCallbackRef.current?.(null);
        return;
      }
      hoverCallbackRef.current?.(
        candleByTimestampRef.current.get(param.time as UTCTimestamp) ?? null,
      );
    });

    bundleRef.current = { chart, candleSeries, volumeSeries, lines, markerApi };
    fittedRef.current = false;

    return () => {
      bundleRef.current = null;
      chart.remove();
    };
  }, [
    timeframe,
    display.ema20,
    display.ema50,
    display.ema200,
    display.bollinger,
    display.donchian,
    display.rsi,
    display.macd,
    display.events,
  ]);

  useEffect(() => {
    const bundle = bundleRef.current;
    if (!bundle) return;

    const candleData: CandlestickData<UTCTimestamp>[] = candles.map((candle) => ({
      time: toTimestamp(candle.open_time),
      open: Number(candle.open),
      high: Number(candle.high),
      low: Number(candle.low),
      close: Number(candle.close),
    }));

    const volumeData: HistogramData<UTCTimestamp>[] = candles.map((candle) => ({
      time: toTimestamp(candle.open_time),
      value: Number(candle.volume),
      color:
        Number(candle.close) >= Number(candle.open)
          ? "rgba(34, 197, 94, 0.35)"
          : "rgba(239, 68, 68, 0.35)",
    }));

    const timeScale = bundle.chart.timeScale();
    const previousVisibleRange = fittedRef.current ? timeScale.getVisibleRange() : null;

    bundle.candleSeries.setData(candleData);
    bundle.volumeSeries.setData(volumeData);
    for (const [key, series] of bundle.lines) {
      series.setData(lineData(indicators, key));
    }

    if (bundle.markerApi) {
      const markers: SeriesMarker<Time>[] = events.map((event) => ({
        time: toTimestamp(event.open_time),
        position: event.marker_position,
        shape: event.marker_shape,
        color: markerColor(event.direction),
        text: event.marker_text,
      }));
      bundle.markerApi.setMarkers(markers);
    }

    const panes = bundle.chart.panes();
    for (let index = 1; index < panes.length; index += 1) {
      panes[index]?.setHeight(150);
    }

    if (candles.length > 0 && !fittedRef.current) {
      timeScale.fitContent();
      fittedRef.current = true;
    } else if (previousVisibleRange) {
      timeScale.setVisibleRange(previousVisibleRange);
    }
  }, [candles, events, indicators]);

  return (
    <div
      ref={containerRef}
      className="h-[760px] min-h-[520px] w-full"
      aria-label={`Graphique TradingView Lightweight Charts BTCUSDC ${timeframe}`}
    />
  );
}
