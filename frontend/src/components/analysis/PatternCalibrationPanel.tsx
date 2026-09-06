"use client";

import { useEffect, useMemo, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { PatternDefinition } from "@/lib/patterns/types";
import {
  fetchPatternCalibrationCandidates,
  fetchPatternCalibrationStatus,
  fetchPatternCalibrationSummary,
} from "@/lib/pattern-calibration/api";
import type {
  CalibrationCandidateFamily,
  CalibrationPivotSource,
  PatternCalibrationCandidate,
  PatternCalibrationStatus,
  PatternCalibrationSummary,
  PatternCalibrationSummaryEntry,
} from "@/lib/pattern-calibration/types";

const SELECT_CLASS =
  "h-9 w-full rounded-md border border-input bg-background px-3 text-sm shadow-xs outline-none focus-visible:border-ring focus-visible:ring-[3px] focus-visible:ring-ring/50 disabled:cursor-not-allowed disabled:opacity-50";

const SOURCE_OPTIONS: Array<{ value: "all" | CalibrationPivotSource; label: string }> = [
  { value: "all", label: "P5 + ZigZag" },
  { value: "p5_pivots", label: "P5 pivots" },
  { value: "zigzag_p7c", label: "ZigZag P7C" },
];

const FAMILY_OPTIONS: Array<{ value: "all" | CalibrationCandidateFamily; label: string }> = [
  { value: "all", label: "Toutes les familles" },
  { value: "double", label: "Double top / bottom" },
  { value: "head_shoulders", label: "Head & Shoulders" },
  { value: "geometry", label: "Géométrie" },
];

type PatternCalibrationPanelProps = {
  timeframe: string;
  patternRegistry: PatternDefinition[];
  selectedCandidate: PatternCalibrationCandidate | null;
  onSelectCandidate: (candidate: PatternCalibrationCandidate | null) => void;
  onFocusCandidate: (candidate: PatternCalibrationCandidate) => void;
};

function formatPercent(value: number): string {
  return new Intl.NumberFormat("fr-FR", {
    style: "percent",
    maximumFractionDigits: 1,
  }).format(value);
}

function formatDate(value: string | null | undefined): string {
  if (!value) return "—";
  return new Intl.DateTimeFormat("fr-FR", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "UTC",
  }).format(new Date(value));
}

function formatMetric(value: number | string | boolean | null): string {
  if (value == null) return "—";
  if (typeof value === "boolean") return value ? "oui" : "non";
  if (typeof value === "number") {
    return new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 4 }).format(value);
  }
  return value;
}

function readableKey(value: string): string {
  return value.replaceAll("_", " ");
}

function sourceLabel(source: CalibrationPivotSource): string {
  return source === "p5_pivots" ? "P5 pivots" : "ZigZag P7C";
}

function statusLabel(candidate: PatternCalibrationCandidate): string {
  if (candidate.accepted) {
    const retained = candidate.metrics.retained_in_p5_registry;
    if (candidate.pivot_source === "p5_pivots" && (retained === false || retained === "false")) {
      return "Accepté · dédupliqué";
    }
    return "Accepté";
  }
  return "Rejeté";
}

function topRejection(entry: PatternCalibrationSummaryEntry | undefined): string {
  if (!entry) return "—";
  const first = Object.entries(entry.rejection_reasons).sort((left, right) => right[1] - left[1])[0];
  return first ? `${readableKey(first[0])} (${first[1]})` : "—";
}

export function PatternCalibrationPanel({
  timeframe,
  patternRegistry,
  selectedCandidate,
  onSelectCandidate,
  onFocusCandidate,
}: PatternCalibrationPanelProps) {
  const [status, setStatus] = useState<PatternCalibrationStatus | null>(null);
  const [summary, setSummary] = useState<PatternCalibrationSummary | null>(null);
  const [candidates, setCandidates] = useState<PatternCalibrationCandidate[]>([]);
  const [pivotSource, setPivotSource] = useState<"all" | CalibrationPivotSource>("all");
  const [acceptedFilter, setAcceptedFilter] = useState<"all" | "accepted" | "rejected">("rejected");
  const [family, setFamily] = useState<"all" | CalibrationCandidateFamily>("all");
  const [patternType, setPatternType] = useState("all");
  const [loadingMeta, setLoadingMeta] = useState(true);
  const [loadingCandidates, setLoadingCandidates] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const patternLabels = useMemo(
    () => new Map(patternRegistry.map((item) => [item.pattern_type, item.label])),
    [patternRegistry],
  );

  const patternTypes = useMemo(() => {
    const values = new Set(summary?.entries.map((entry) => entry.pattern_type) ?? []);
    return [...values].sort((left, right) => {
      const leftLabel = patternLabels.get(left) ?? readableKey(left);
      const rightLabel = patternLabels.get(right) ?? readableKey(right);
      return leftLabel.localeCompare(rightLabel, "fr");
    });
  }, [patternLabels, summary]);

  const comparisonRows = useMemo(() => {
    if (!summary) return [];
    return patternTypes.map((type) => ({
      type,
      p5: summary.entries.find(
        (entry) => entry.pattern_type === type && entry.pivot_source === "p5_pivots",
      ),
      zigzag: summary.entries.find(
        (entry) => entry.pattern_type === type && entry.pivot_source === "zigzag_p7c",
      ),
    }));
  }, [patternTypes, summary]);

  useEffect(() => {
    let cancelled = false;
    queueMicrotask(() => {
      if (cancelled) return;
      setLoadingMeta(true);
      setError(null);
    });
    Promise.all([
      fetchPatternCalibrationStatus(timeframe),
      fetchPatternCalibrationSummary(timeframe),
    ])
      .then(([nextStatus, nextSummary]) => {
        if (cancelled) return;
        setStatus(nextStatus);
        setSummary(nextSummary);
      })
      .catch((reason: unknown) => {
        if (cancelled) return;
        setStatus(null);
        setSummary(null);
        setError(reason instanceof Error ? reason.message : "Calibration P8A indisponible.");
      })
      .finally(() => {
        if (!cancelled) setLoadingMeta(false);
      });
    return () => {
      cancelled = true;
    };
  }, [timeframe]);

  useEffect(() => {
    let cancelled = false;
    queueMicrotask(() => {
      if (cancelled) return;
      setLoadingCandidates(true);
      setError(null);
    });
    fetchPatternCalibrationCandidates({
      timeframe,
      pivotSources: pivotSource === "all" ? undefined : [pivotSource],
      patternTypes: patternType === "all" ? undefined : [patternType],
      candidateFamilies: family === "all" ? undefined : [family],
      accepted:
        acceptedFilter === "all" ? undefined : acceptedFilter === "accepted",
      limit: 20_000,
    })
      .then((rows) => {
        if (!cancelled) setCandidates(rows);
      })
      .catch((reason: unknown) => {
        if (cancelled) return;
        setCandidates([]);
        setError(reason instanceof Error ? reason.message : "Candidats P8A indisponibles.");
      })
      .finally(() => {
        if (!cancelled) setLoadingCandidates(false);
      });
    return () => {
      cancelled = true;
    };
  }, [acceptedFilter, family, patternType, pivotSource, timeframe]);

  const selectedInList = selectedCandidate
    ? candidates.some((candidate) => candidate.candidate_key === selectedCandidate.candidate_key)
    : false;

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold">Calibration des figures · {timeframe}</h3>
          <p className="text-xs text-muted-foreground">
            Inspection P8A uniquement : mêmes règles P5.v2, deux sources de pivots, aucun recalcul frontend.
          </p>
        </div>
        {selectedCandidate ? (
          <Button type="button" size="sm" variant="outline" onClick={() => onSelectCandidate(null)}>
            Quitter l&apos;inspection
          </Button>
        ) : null}
      </div>

      {error ? (
        <div className="rounded-md border border-destructive/40 bg-destructive/5 px-3 py-2 text-xs text-destructive">
          {error}
        </div>
      ) : null}

      <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
        <SnapshotCard
          title="P5 pivots"
          candidates={status?.p5_candidates}
          accepted={status?.p5_accepted}
          loading={loadingMeta}
        />
        <SnapshotCard
          title="ZigZag P7C"
          candidates={status?.zigzag_candidates}
          accepted={status?.zigzag_accepted}
          loading={loadingMeta}
        />
        <Card className="gap-2 py-3">
          <CardHeader className="px-3">
            <CardDescription>Versions</CardDescription>
            <CardTitle className="text-sm">{status?.calibration_version ?? "—"}</CardTitle>
          </CardHeader>
          <CardContent className="px-3 text-xs text-muted-foreground">
            P5 {status?.pattern_registry_version ?? "—"} · ZigZag {status?.zigzag_registry_version ?? "—"}
          </CardContent>
        </Card>
        <Card className="gap-2 py-3">
          <CardHeader className="px-3">
            <CardDescription>Snapshot</CardDescription>
            <CardTitle className="text-sm">{status?.symbol ?? "BTCUSDC"} · {timeframe}</CardTitle>
          </CardHeader>
          <CardContent className="px-3 text-xs text-muted-foreground">
            {formatDate(status?.created_at)}
          </CardContent>
        </Card>
      </div>

      <Card className="gap-2 py-3">
        <CardHeader className="px-3">
          <CardTitle className="text-sm">Comparaison P5 ↔ ZigZag</CardTitle>
          <CardDescription>
            Les taux décrivent la conformité aux règles P5.v2 ; ils ne classent pas une source comme meilleure.
          </CardDescription>
        </CardHeader>
        <CardContent className="max-h-52 overflow-auto px-3">
          {loadingMeta ? (
            <p className="text-xs text-muted-foreground">Chargement du résumé…</p>
          ) : (
            <table className="w-full min-w-[760px] text-left text-xs">
              <thead className="sticky top-0 bg-background text-muted-foreground">
                <tr className="border-b">
                  <th className="py-2 pr-3 font-medium">Pattern</th>
                  <th className="py-2 pr-3 font-medium">P5 accepté / candidats</th>
                  <th className="py-2 pr-3 font-medium">P5 rejet principal</th>
                  <th className="py-2 pr-3 font-medium">ZigZag accepté / candidats</th>
                  <th className="py-2 font-medium">ZigZag rejet principal</th>
                </tr>
              </thead>
              <tbody>
                {comparisonRows.map(({ type, p5, zigzag }) => (
                  <tr key={type} className="border-b last:border-0">
                    <td className="py-2 pr-3 font-medium">{patternLabels.get(type) ?? readableKey(type)}</td>
                    <td className="py-2 pr-3 tabular-nums">
                      {p5 ? `${p5.accepted} / ${p5.candidates} · ${formatPercent(p5.acceptance_rate)}` : "—"}
                    </td>
                    <td className="py-2 pr-3 text-muted-foreground">{topRejection(p5)}</td>
                    <td className="py-2 pr-3 tabular-nums">
                      {zigzag ? `${zigzag.accepted} / ${zigzag.candidates} · ${formatPercent(zigzag.acceptance_rate)}` : "—"}
                    </td>
                    <td className="py-2 text-muted-foreground">{topRejection(zigzag)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>

      <div className="grid gap-3 2xl:grid-cols-[minmax(0,1.15fr)_minmax(340px,0.85fr)]">
        <Card className="gap-2 py-3">
          <CardHeader className="px-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <CardTitle className="text-sm">Candidats</CardTitle>
                <CardDescription>{loadingCandidates ? "Chargement…" : `${candidates.length.toLocaleString("fr-FR")} résultat(s)`}</CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent className="space-y-3 px-3">
            <div className="grid gap-2 md:grid-cols-2 xl:grid-cols-4">
              <select className={SELECT_CLASS} value={pivotSource} onChange={(event) => setPivotSource(event.currentTarget.value as typeof pivotSource)}>
                {SOURCE_OPTIONS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
              </select>
              <select className={SELECT_CLASS} value={acceptedFilter} onChange={(event) => setAcceptedFilter(event.currentTarget.value as typeof acceptedFilter)}>
                <option value="all">Acceptés + rejetés</option>
                <option value="accepted">Acceptés</option>
                <option value="rejected">Rejetés</option>
              </select>
              <select className={SELECT_CLASS} value={family} onChange={(event) => setFamily(event.currentTarget.value as typeof family)}>
                {FAMILY_OPTIONS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
              </select>
              <select className={SELECT_CLASS} value={patternType} onChange={(event) => setPatternType(event.currentTarget.value)}>
                <option value="all">Tous les patterns</option>
                {patternTypes.map((type) => <option key={type} value={type}>{patternLabels.get(type) ?? readableKey(type)}</option>)}
              </select>
            </div>

            <div className="max-h-[420px] space-y-1.5 overflow-auto pr-1">
              {candidates.map((candidate) => {
                const active = selectedCandidate?.candidate_key === candidate.candidate_key;
                return (
                  <button
                    key={candidate.candidate_key}
                    type="button"
                    className={`w-full rounded-md border p-2 text-left text-xs transition-colors ${active ? "bg-muted" : "bg-background/60 hover:bg-muted/40"}`}
                    onClick={() => onSelectCandidate(candidate)}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-medium">
                        {sourceLabel(candidate.pivot_source)} · {patternLabels.get(candidate.pattern_type) ?? readableKey(candidate.pattern_type)}
                      </span>
                      <span className={candidate.accepted ? "text-emerald-500" : "text-amber-500"}>
                        {statusLabel(candidate)}
                      </span>
                    </div>
                    <div className="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-muted-foreground">
                      <span>{formatDate(candidate.start_time)} → {formatDate(candidate.end_time)}</span>
                      <span>détecté {formatDate(candidate.detected_at)}</span>
                    </div>
                    {!candidate.accepted && candidate.primary_rejection_reason ? (
                      <p className="mt-1 text-muted-foreground">{readableKey(candidate.primary_rejection_reason)}</p>
                    ) : null}
                  </button>
                );
              })}
              {!loadingCandidates && candidates.length === 0 ? (
                <p className="rounded-md border border-dashed p-3 text-xs text-muted-foreground">Aucun candidat pour ces filtres.</p>
              ) : null}
            </div>
          </CardContent>
        </Card>

        <CandidateInspector
          candidate={selectedCandidate}
          patternLabel={selectedCandidate ? patternLabels.get(selectedCandidate.pattern_type) : undefined}
          selectedInList={selectedInList}
          onFocusCandidate={onFocusCandidate}
        />
      </div>
    </div>
  );
}

function SnapshotCard({
  title,
  candidates,
  accepted,
  loading,
}: {
  title: string;
  candidates: number | undefined;
  accepted: number | undefined;
  loading: boolean;
}) {
  const rate = candidates && accepted != null ? accepted / candidates : null;
  return (
    <Card className="gap-2 py-3">
      <CardHeader className="px-3">
        <CardDescription>{title}</CardDescription>
        <CardTitle className="text-lg tabular-nums">
          {loading ? "…" : `${accepted ?? 0} / ${candidates ?? 0}`}
        </CardTitle>
      </CardHeader>
      <CardContent className="px-3 text-xs text-muted-foreground">
        {rate == null ? "—" : `${formatPercent(rate)} acceptés par les règles`}
      </CardContent>
    </Card>
  );
}

function CandidateInspector({
  candidate,
  patternLabel,
  selectedInList,
  onFocusCandidate,
}: {
  candidate: PatternCalibrationCandidate | null;
  patternLabel?: string;
  selectedInList: boolean;
  onFocusCandidate: (candidate: PatternCalibrationCandidate) => void;
}) {
  if (!candidate) {
    return (
      <Card className="gap-2 py-3">
        <CardHeader className="px-3">
          <CardTitle className="text-sm">Inspection</CardTitle>
          <CardDescription>Sélectionne un candidat pour lire ses diagnostics. Le chart reste inchangé tant que tu ne demandes pas explicitement le focus.</CardDescription>
        </CardHeader>
      </Card>
    );
  }

  const metricEntries = Object.entries(candidate.metrics).sort(([left], [right]) => left.localeCompare(right));
  return (
    <Card className="gap-2 py-3">
      <CardHeader className="px-3">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div>
            <CardTitle className="text-sm">{patternLabel ?? readableKey(candidate.pattern_type)}</CardTitle>
            <CardDescription>{sourceLabel(candidate.pivot_source)} · {statusLabel(candidate)}</CardDescription>
          </div>
          <div className="flex items-center gap-2">
            {!selectedInList ? <span className="text-[11px] text-muted-foreground">hors filtres courants</span> : null}
            <Button type="button" size="sm" variant="outline" onClick={() => onFocusCandidate(candidate)}>
              Voir sur le chart
            </Button>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-3 px-3 text-xs">
        <div className="grid gap-1.5 sm:grid-cols-2">
          <Detail label="Début" value={formatDate(candidate.start_time)} />
          <Detail label="Fin" value={formatDate(candidate.end_time)} />
          <Detail label="Détecté à" value={formatDate(candidate.detected_at)} />
          <Detail label="Pattern registry" value={candidate.pattern_key ?? "non retenu"} />
        </div>

        {!candidate.accepted ? (
          <div>
            <p className="font-medium">Raisons de rejet</p>
            <div className="mt-1 flex flex-wrap gap-1">
              {candidate.rejection_reasons.map((reason, index) => (
                <span key={reason} className={`rounded border px-1.5 py-0.5 ${index === 0 ? "font-medium" : "text-muted-foreground"}`}>
                  {readableKey(reason)}
                </span>
              ))}
            </div>
          </div>
        ) : null}

        {candidate.diagnostic_flags.length > 0 ? (
          <div>
            <p className="font-medium">Flags diagnostiques</p>
            <p className="mt-1 text-muted-foreground">{candidate.diagnostic_flags.map(readableKey).join(" · ")}</p>
          </div>
        ) : null}

        <div>
          <p className="font-medium">Points causaux</p>
          <div className="mt-1 space-y-1">
            {candidate.points.map((point, index) => (
              <div key={`${point.time}:${point.kind}:${index}`} className="grid grid-cols-[32px_1fr_auto] gap-2 rounded border px-2 py-1">
                <span className="uppercase text-muted-foreground">{point.kind === "high" ? "H" : point.kind === "low" ? "L" : point.kind}</span>
                <span>{formatDate(point.time)} · connu {formatDate(point.confirmed_at)}</span>
                <span className="font-medium tabular-nums">{formatMetric(point.price)}</span>
              </div>
            ))}
          </div>
        </div>

        <div>
          <p className="font-medium">Métriques P8A / P5.v2</p>
          <div className="mt-1 grid gap-1 sm:grid-cols-2">
            {metricEntries.map(([key, value]) => (
              <Detail key={key} label={readableKey(key)} value={formatMetric(value)} />
            ))}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

function Detail({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-start justify-between gap-3 rounded border px-2 py-1">
      <span className="text-muted-foreground">{label}</span>
      <span className="text-right font-medium tabular-nums">{value}</span>
    </div>
  );
}
