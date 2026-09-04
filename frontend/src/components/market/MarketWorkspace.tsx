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
import {
  TradingViewChart,
  type ChartDisplayOptions,
} from "@/components/market/TradingViewChart";
import {
  fetchAnalysisStatus,
  fetchEvents,
  fetchIndicators,
} from "@/lib/analysis/api";
import type {
  AnalysisStatus,
  IndicatorSnapshot,
  TechnicalEvent,
} from "@/lib/analysis/types";
import { appConfig } from "@/lib/config";
import { fetchCandles, fetchMarketCoverage } from "@/lib/market/api";
import { clampIso, timeframeToMs } from "@/lib/market/timeframes";
import type { MarketCandle, MarketCoverage } from "@/lib/market/types";

const INITIAL_BARS = 1200;
const HISTORY_BATCH = 1200;

const INITIAL_DISPLAY: ChartDisplayOptions = {
  ema20: true,
  ema50: true,
  ema200: true,
  bollinger: false,
  donchian: false,
  rsi: false,
  macd: false,
  events: true,
};

type MarketWindow = {
  candles: MarketCandle[];
  indicators: IndicatorSnapshot[];
  events: TechnicalEvent[];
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

export function MarketWorkspace() {
  const [coverages, setCoverages] = useState<MarketCoverage[]>([]);
  const [timeframe, setTimeframe] = useState<string | null>(null);
  const [candles, setCandles] = useState<MarketCandle[]>([]);
  const [indicators, setIndicators] = useState<IndicatorSnapshot[]>([]);
  const [events, setEvents] = useState<TechnicalEvent[]>([]);
  const [analysisStatus, setAnalysisStatus] = useState<AnalysisStatus | null>(null);
  const [display, setDisplay] = useState<ChartDisplayOptions>(INITIAL_DISPLAY);
  const [hoveredCandle, setHoveredCandle] = useState<MarketCandle | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadingOlder, setLoadingOlder] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const requestIdRef = useRef(0);

  const coverage = useMemo(
    () => coverages.find((item) => item.timeframe === timeframe) ?? null,
    [coverages, timeframe],
  );

  const indicatorByTime = useMemo(
    () => new Map(indicators.map((item) => [item.open_time, item])),
    [indicators],
  );
  const displayCandle = hoveredCandle ?? candles.at(-1) ?? null;
  const displayIndicators = displayCandle
    ? (indicatorByTime.get(displayCandle.open_time) ?? null)
    : null;
  const displayEvents = useMemo(
    () =>
      displayCandle
        ? events.filter((event) => event.open_time === displayCandle.open_time)
        : [],
    [displayCandle, events],
  );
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
      const [nextCandles, nextIndicators, nextEvents] = await Promise.all([
        fetchCandles({ timeframe: selectedTimeframe, from, to, limit }),
        fetchIndicators({ timeframe: selectedTimeframe, from, to, limit }),
        fetchEvents({ timeframe: selectedTimeframe, from, to, limit: 5000 }),
      ]);
      return {
        candles: nextCandles,
        indicators: nextIndicators,
        events: nextEvents,
      };
    },
    [],
  );

  const fetchInitialWindow = useCallback(
    async (
      selectedTimeframe: string,
      selectedCoverage: MarketCoverage | null,
    ): Promise<MarketWindow> => {
      if (!selectedCoverage?.last_closed_open_time || selectedCoverage.closed_candle_count === 0) {
        return { candles: [], indicators: [], events: [] };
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
        const nextCoverages = await fetchMarketCoverage();
        const nextCoverage = preferredCoverage(nextCoverages);
        const nextTimeframe = nextCoverage?.timeframe ?? null;
        const [window, status] = nextTimeframe
          ? await Promise.all([
              fetchInitialWindow(nextTimeframe, nextCoverage),
              fetchAnalysisStatus(nextTimeframe),
            ])
          : [{ candles: [], indicators: [], events: [] } satisfies MarketWindow, null];

        if (cancelled || requestId !== requestIdRef.current) return;
        setCoverages(nextCoverages);
        setTimeframe(nextTimeframe);
        setCandles(window.candles);
        setIndicators(window.indicators);
        setEvents(window.events);
        setAnalysisStatus(status);
        setHoveredCandle(null);
        setError(null);
      } catch (reason: unknown) {
        if (cancelled || requestId !== requestIdRef.current) return;
        setCandles([]);
        setIndicators([]);
        setEvents([]);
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
        const [window, status] = await Promise.all([
          fetchInitialWindow(selectedTimeframe, selectedCoverage),
          fetchAnalysisStatus(selectedTimeframe),
        ]);
        if (requestId !== requestIdRef.current) return;
        setCandles(window.candles);
        setIndicators(window.indicators);
        setEvents(window.events);
        setAnalysisStatus(status);
      } catch (reason: unknown) {
        if (requestId !== requestIdRef.current) return;
        setCandles([]);
        setIndicators([]);
        setEvents([]);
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
      const nextCoverages = await fetchMarketCoverage();
      const nextTimeframe =
        timeframe && nextCoverages.some((item) => item.timeframe === timeframe)
          ? timeframe
          : (preferredCoverage(nextCoverages)?.timeframe ?? null);
      const nextCoverage =
        nextCoverages.find((item) => item.timeframe === nextTimeframe) ?? null;
      const [window, status] = nextTimeframe
        ? await Promise.all([
            fetchInitialWindow(nextTimeframe, nextCoverage),
            fetchAnalysisStatus(nextTimeframe),
          ])
        : [{ candles: [], indicators: [], events: [] } satisfies MarketWindow, null];

      if (requestId !== requestIdRef.current) return;
      setCoverages(nextCoverages);
      setTimeframe(nextTimeframe);
      setCandles(window.candles);
      setIndicators(window.indicators);
      setEvents(window.events);
      setAnalysisStatus(status);
    } catch (reason: unknown) {
      if (requestId !== requestIdRef.current) return;
      setError(reason instanceof Error ? reason.message : "Rafraîchissement impossible.");
    } finally {
      if (requestId === requestIdRef.current) setLoading(false);
    }
  }, [fetchInitialWindow, timeframe]);

  const toggleDisplay = useCallback((key: keyof ChartDisplayOptions) => {
    setDisplay((current) => ({ ...current, [key]: !current[key] }));
  }, []);

  const hasOlder = Boolean(
    coverage?.first_open_time &&
      candles[0] &&
      Date.parse(candles[0].open_time) > Date.parse(coverage.first_open_time),
  );

  return (
    <main className="min-h-screen bg-background text-foreground">
      <div className="mx-auto flex w-full max-w-[1700px] flex-col gap-6 p-4 md:p-6">
        <header className="flex flex-col gap-2 md:flex-row md:items-end md:justify-between">
          <div>
            <p className="text-sm text-muted-foreground">Market analytics</p>
            <h1 className="text-2xl font-semibold tracking-tight">{appConfig.symbol}</h1>
            <p className="text-sm text-muted-foreground">
              Binance Spot · bougies closes · UTC · indicateurs P4.v1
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
                  TradingView Lightweight Charts™ · indicateurs et événements calculés par FastAPI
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
              <Stat label="Events" value={formatCompact(analysisStatus?.events)} />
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

            <div className="flex flex-wrap items-center gap-2">
              <span className="mr-1 text-xs font-medium text-muted-foreground">Affichage</span>
              <Toggle label="EMA20" active={display.ema20} onClick={() => toggleDisplay("ema20")} />
              <Toggle label="EMA50" active={display.ema50} onClick={() => toggleDisplay("ema50")} />
              <Toggle label="EMA200" active={display.ema200} onClick={() => toggleDisplay("ema200")} />
              <Toggle label="Bollinger" active={display.bollinger} onClick={() => toggleDisplay("bollinger")} />
              <Toggle label="Donchian" active={display.donchian} onClick={() => toggleDisplay("donchian")} />
              <Toggle label="RSI" active={display.rsi} onClick={() => toggleDisplay("rsi")} />
              <Toggle label="MACD" active={display.macd} onClick={() => toggleDisplay("macd")} />
              <Toggle label="Markers" active={display.events} onClick={() => toggleDisplay("events")} />
            </div>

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
                  events={events}
                  display={display}
                  onHoverCandle={setHoveredCandle}
                />

                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-8">
                  <IndicatorMetric label="RSI 14" value={displayIndicators?.values.rsi_14} />
                  <IndicatorMetric label="ADX 14" value={displayIndicators?.values.adx_14} />
                  <IndicatorMetric label="ATR %" value={displayIndicators?.values.atr_pct_14} />
                  <IndicatorMetric label="Vol ratio" value={displayIndicators?.values.volume_ratio_20} />
                  <IndicatorMetric label="MFI 14" value={displayIndicators?.values.mfi_14} />
                  <IndicatorMetric label="CMF 20" value={displayIndicators?.values.cmf_20} digits={3} />
                  <IndicatorMetric label="BB width %" value={displayIndicators?.values.bb_width_pct_20_2} />
                  <IndicatorMetric label="EMA200 dist %" value={displayIndicators?.values.ema_200_distance_pct} />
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
                  <span>{events.length.toLocaleString("fr-FR")} events dans la fenêtre</span>
                  <span>·</span>
                  <span>{loadedSynthetic.toLocaleString("fr-FR")} proxy</span>
                </div>
              </>
            )}
          </CardContent>
        </Card>
      </div>
    </main>
  );
}

function Toggle({ label, active, onClick }: { label: string; active: boolean; onClick: () => void }) {
  return (
    <Button type="button" size="sm" variant={active ? "default" : "outline"} onClick={onClick}>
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
    <div className="rounded-lg border bg-muted/10 px-3 py-2 text-sm">
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="mt-1 font-medium tabular-nums">{formatNumber(value, digits)}</p>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <span className="inline-flex gap-1.5 tabular-nums">
      <span className="text-muted-foreground">{label}</span>
      <span className="font-medium">{value}</span>
    </span>
  );
}
