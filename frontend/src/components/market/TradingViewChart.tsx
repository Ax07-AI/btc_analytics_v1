"use client";

import {
  CandlestickSeries,
  ColorType,
  createChart,
  type IChartApi,
} from "lightweight-charts";
import { useEffect, useRef } from "react";

/**
 * P1 integration boundary for TradingView Lightweight Charts™.
 *
 * No Binance data, indicators, markers or patterns are loaded here yet.
 * Future phases will feed canonical backend data into this component/adapters.
 */
export function TradingViewChart() {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!containerRef.current) return;

    const chart: IChartApi = createChart(containerRef.current, {
      autoSize: true,
      height: 460,
      layout: {
        background: { type: ColorType.Solid, color: "#0b0d12" },
        textColor: "#c9d1d9",
        attributionLogo: true,
      },
      grid: {
        vertLines: { color: "#1c2128" },
        horzLines: { color: "#1c2128" },
      },
      timeScale: {
        timeVisible: true,
        secondsVisible: false,
      },
    });

    chart.addSeries(CandlestickSeries, {
      priceLineVisible: true,
      lastValueVisible: true,
    });

    return () => chart.remove();
  }, []);

  return (
    <div
      ref={containerRef}
      className="chart"
      aria-label="TradingView Lightweight Charts preview for BTCUSDC"
    />
  );
}
