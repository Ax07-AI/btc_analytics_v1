"use client";

import { useMemo, useState, type ReactNode } from "react";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { runForwardAnalysis } from "@/lib/forward-analysis/api";
import type {
  AnchorSpec,
  ConditionKind,
  ConditionSpec,
  ForwardAnalysisRequest,
  ForwardAnalysisResponse,
  HorizonOutcome,
  HorizonStatistics,
  IndicatorOperator,
  PatternStatus,
  SequenceStepSpec,
} from "@/lib/forward-analysis/types";

type RegistryIndicator = {
  key: string;
  label: string;
  family: string;
  description?: string;
};

type RegistryEvent = {
  event_type: string;
  label: string;
  family: string;
};

type RegistryPattern = {
  pattern_type: string;
  label: string;
  family: string;
  description?: string;
};

type ForwardAnalysisPanelProps = {
  timeframe: string;
  indicatorRegistry: RegistryIndicator[];
  eventRegistry: RegistryEvent[];
  patternRegistry: RegistryPattern[];
};

type QueryMode = "context" | "sequence";

type ConditionDraft = {
  id: number;
  kind: ConditionKind;
  indicatorKey: string;
  op: IndicatorOperator;
  value: string;
  minValue: string;
  maxValue: string;
  eventType: string;
  patternType: string;
  status: PatternStatus;
  withinPreviousBars: string;
  minQualityScore: string;
};

type SequenceStepDraft = {
  id: number;
  kind: "event" | "pattern_transition";
  eventType: string;
  patternType: string;
  status: PatternStatus;
  withinBars: string;
};

const MAX_OCCURRENCE_ROWS = 250;

const SELECT_CLASS =
  "h-9 w-full rounded-md border border-input bg-background px-3 text-sm shadow-xs outline-none focus-visible:border-ring focus-visible:ring-[3px] focus-visible:ring-ring/50 disabled:cursor-not-allowed disabled:opacity-50";

const PATTERN_STATUSES: Array<{ value: PatternStatus; label: string }> = [
  { value: "forming", label: "Formation" },
  { value: "confirmed", label: "Confirmé" },
  { value: "failed", label: "Échec" },
  { value: "invalidated", label: "Invalidé" },
];

const OPERATORS: Array<{ value: IndicatorOperator; label: string }> = [
  { value: "gt", label: ">" },
  { value: "gte", label: "≥" },
  { value: "lt", label: "<" },
  { value: "lte", label: "≤" },
  { value: "eq", label: "=" },
  { value: "between", label: "entre" },
];

function preferredEvent(registry: RegistryEvent[], eventType: string): string {
  return registry.find((item) => item.event_type === eventType)?.event_type ?? registry[0]?.event_type ?? "";
}

function preferredIndicator(registry: RegistryIndicator[], key: string): string {
  return registry.find((item) => item.key === key)?.key ?? registry[0]?.key ?? "";
}

function preferredPattern(registry: RegistryPattern[]): string {
  return registry[0]?.pattern_type ?? "";
}

function newCondition(
  id: number,
  indicatorRegistry: RegistryIndicator[],
  eventRegistry: RegistryEvent[],
  patternRegistry: RegistryPattern[],
): ConditionDraft {
  return {
    id,
    kind: "indicator",
    indicatorKey: preferredIndicator(indicatorRegistry, "rsi_14"),
    op: "between",
    value: "50",
    minValue: "50",
    maxValue: "60",
    eventType: preferredEvent(eventRegistry, "rsi_cross_50_up"),
    patternType: preferredPattern(patternRegistry),
    status: "confirmed",
    withinPreviousBars: "0",
    minQualityScore: "70",
  };
}

function newSequenceStep(
  id: number,
  eventRegistry: RegistryEvent[],
  patternRegistry: RegistryPattern[],
  preferredEventType: string,
  withinBars: string,
): SequenceStepDraft {
  return {
    id,
    kind: "event",
    eventType: preferredEvent(eventRegistry, preferredEventType),
    patternType: preferredPattern(patternRegistry),
    status: "confirmed",
    withinBars,
  };
}

function numberFromText(value: string, label: string): number {
  const parsed = Number(value.replace(",", "."));
  if (!Number.isFinite(parsed)) throw new Error(`${label} doit être un nombre valide.`);
  return parsed;
}

function boundedIntFromText(
  value: string,
  label: string,
  minimum: number,
  maximum: number,
): number {
  const parsed = numberFromText(value, label);
  if (!Number.isInteger(parsed) || parsed < minimum || parsed > maximum) {
    throw new Error(`${label} doit être compris entre ${minimum} et ${maximum}.`);
  }
  return parsed;
}

function boundedNumberFromText(
  value: string,
  label: string,
  minimum: number,
  maximum: number,
): number {
  const parsed = numberFromText(value, label);
  if (parsed < minimum || parsed > maximum) {
    throw new Error(`${label} doit être compris entre ${minimum} et ${maximum}.`);
  }
  return parsed;
}

function optionalThreshold(value: string, label: string): number | undefined {
  if (!value.trim()) return undefined;
  const parsed = numberFromText(value, label);
  if (parsed <= 0 || parsed > 100) {
    throw new Error(`${label} doit être strictement positif et inférieur ou égal à 100.`);
  }
  return parsed;
}

function toIso(localValue: string): string | undefined {
  if (!localValue) return undefined;
  const date = new Date(localValue);
  if (Number.isNaN(date.getTime())) throw new Error("Plage temporelle invalide.");
  return date.toISOString();
}

function formatPct(value: number | null | undefined, digits = 2): string {
  if (value == null || !Number.isFinite(value)) return "—";
  return `${new Intl.NumberFormat("fr-FR", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
    signDisplay: "always",
  }).format(value)} %`;
}

function formatPrice(value: number): string {
  return new Intl.NumberFormat("fr-FR", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
}

function formatDate(value: string): string {
  return new Intl.DateTimeFormat("fr-FR", {
    dateStyle: "medium",
    timeZone: "UTC",
  }).format(new Date(value));
}

function firstHitLabel(value: HorizonOutcome["first_hit"]): string {
  if (value === "up") return "Seuil haut";
  if (value === "down") return "Seuil bas";
  if (value === "ambiguous_same_candle") return "Ambigu même bougie";
  if (value === "none") return "Aucun";
  return "—";
}

function incompleteReasonLabel(value: HorizonOutcome["incomplete_reason"]): string {
  if (value === "end_of_series") return "Fin de série";
  if (value === "data_gap") return "Gap de données";
  return "—";
}

export function ForwardAnalysisPanel({
  timeframe,
  indicatorRegistry,
  eventRegistry,
  patternRegistry,
}: ForwardAnalysisPanelProps) {
  const [mode, setMode] = useState<QueryMode>("context");
  const [anchorKind, setAnchorKind] = useState<"event" | "pattern_transition">("event");
  const [anchorEventType, setAnchorEventType] = useState("");
  const [anchorPatternType, setAnchorPatternType] = useState("");
  const [anchorPatternStatus, setAnchorPatternStatus] = useState<PatternStatus>("confirmed");
  const [conditions, setConditions] = useState<ConditionDraft[]>(() => [
    newCondition(1, indicatorRegistry, eventRegistry, patternRegistry),
  ]);
  const [sequenceSteps, setSequenceSteps] = useState<SequenceStepDraft[]>(() => [
    newSequenceStep(1, eventRegistry, patternRegistry, "rsi_cross_50_up", ""),
    newSequenceStep(2, eventRegistry, patternRegistry, "ema_20_cross_50_up", "20"),
  ]);
  const [finalConditions, setFinalConditions] = useState<ConditionDraft[]>([]);
  const [nextDraftId, setNextDraftId] = useState(10);
  const [fromTime, setFromTime] = useState("");
  const [toTime, setToTime] = useState("");
  const [maxOccurrences, setMaxOccurrences] = useState("500");
  const [horizonsText, setHorizonsText] = useState("1, 3, 5, 10, 20");
  const [firstHitUp, setFirstHitUp] = useState("2");
  const [firstHitDown, setFirstHitDown] = useState("2");
  const [persistRun, setPersistRun] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ForwardAnalysisResponse | null>(null);
  const [selectedHorizon, setSelectedHorizon] = useState(20);

  const effectiveAnchorEvent = anchorEventType || preferredEvent(eventRegistry, "ema_20_cross_50_up");
  const effectiveAnchorPattern = anchorPatternType || preferredPattern(patternRegistry);

  const syntheticAnchorCount = useMemo(
    () => result?.occurrences.filter((item) => item.candle_provenance === "synthetic_proxy").length ?? 0,
    [result],
  );

  const selectedStatistics = useMemo(
    () => result?.statistics.find((item) => item.horizon === selectedHorizon) ?? null,
    [result, selectedHorizon],
  );

  const selectedOccurrences = useMemo(
    () =>
      result?.occurrences.map((occurrence) => ({
        occurrence,
        outcome: occurrence.horizons.find((item) => item.horizon === selectedHorizon) ?? null,
      })) ?? [],
    [result, selectedHorizon],
  );

  const selectedFutureSyntheticCount = useMemo(
    () => selectedOccurrences.filter((item) => item.outcome?.future_contains_synthetic).length,
    [selectedOccurrences],
  );

  function addCondition(target: "context" | "final") {
    const currentCount = target === "context" ? conditions.length : finalConditions.length;
    if (currentCount >= 25) {
      setError("Le backend accepte au maximum 25 conditions.");
      return;
    }
    const draft = newCondition(nextDraftId, indicatorRegistry, eventRegistry, patternRegistry);
    setNextDraftId((value) => value + 1);
    if (target === "context") setConditions((current) => [...current, draft]);
    else setFinalConditions((current) => [...current, draft]);
  }

  function updateCondition(target: "context" | "final", id: number, patch: Partial<ConditionDraft>) {
    const setter = target === "context" ? setConditions : setFinalConditions;
    setter((current) => current.map((item) => (item.id === id ? { ...item, ...patch } : item)));
  }

  function removeCondition(target: "context" | "final", id: number) {
    const setter = target === "context" ? setConditions : setFinalConditions;
    setter((current) => current.filter((item) => item.id !== id));
  }

  function addSequenceStep() {
    if (sequenceSteps.length >= 10) {
      setError("Le backend accepte au maximum 10 étapes de séquence.");
      return;
    }
    const draft = newSequenceStep(
      nextDraftId,
      eventRegistry,
      patternRegistry,
      "ema_20_cross_50_up",
      "20",
    );
    setNextDraftId((value) => value + 1);
    setSequenceSteps((current) => [...current, draft]);
  }

  function updateSequenceStep(id: number, patch: Partial<SequenceStepDraft>) {
    setSequenceSteps((current) => current.map((item) => (item.id === id ? { ...item, ...patch } : item)));
  }

  function removeSequenceStep(id: number) {
    setSequenceSteps((current) => (current.length <= 2 ? current : current.filter((item) => item.id !== id)));
  }

  function buildAnchor(): AnchorSpec {
    if (anchorKind === "event") {
      if (!effectiveAnchorEvent) throw new Error("Aucun événement n'est disponible dans le registry.");
      return { kind: "event", event_type: effectiveAnchorEvent };
    }
    if (!effectiveAnchorPattern) throw new Error("Aucune figure n'est disponible dans le registry.");
    return {
      kind: "pattern_transition",
      pattern_type: effectiveAnchorPattern,
      status: anchorPatternStatus,
    };
  }

  function buildCondition(draft: ConditionDraft): ConditionSpec {
    if (draft.kind === "indicator") {
      const indicatorKey = draft.indicatorKey || preferredIndicator(indicatorRegistry, "rsi_14");
      if (!indicatorKey) throw new Error("Aucun indicateur n'est disponible dans le registry.");
      if (draft.op === "between") {
        const minimum = numberFromText(draft.minValue, "Minimum");
        const maximum = numberFromText(draft.maxValue, "Maximum");
        if (minimum > maximum) throw new Error("Le minimum doit être inférieur ou égal au maximum.");
        return {
          kind: "indicator",
          indicator_key: indicatorKey,
          op: draft.op,
          min_value: minimum,
          max_value: maximum,
        };
      }
      return {
        kind: "indicator",
        indicator_key: indicatorKey,
        op: draft.op,
        value: numberFromText(draft.value, "Valeur"),
      };
    }

    if (draft.kind === "event") {
      const eventType = draft.eventType || eventRegistry[0]?.event_type;
      if (!eventType) throw new Error("Aucun événement n'est disponible dans le registry.");
      return {
        kind: "event",
        event_type: eventType,
        within_previous_bars: boundedIntFromText(draft.withinPreviousBars || "0", "Lookback", 0, 500),
      };
    }

    const patternType = draft.patternType || patternRegistry[0]?.pattern_type;
    if (!patternType) throw new Error("Aucune figure n'est disponible dans le registry.");
    return {
      kind: "pattern_transition",
      pattern_type: patternType,
      status: draft.status,
      within_previous_bars: boundedIntFromText(draft.withinPreviousBars || "0", "Lookback", 0, 500),
      min_quality_score: draft.minQualityScore.trim()
        ? boundedNumberFromText(draft.minQualityScore, "Qualité minimale", 0, 100)
        : undefined,
    };
  }

  function buildSequenceStep(draft: SequenceStepDraft, index: number): SequenceStepSpec {
    let item: AnchorSpec;
    if (draft.kind === "event") {
      const eventType = draft.eventType || eventRegistry[0]?.event_type;
      if (!eventType) throw new Error("Aucun événement n'est disponible dans le registry.");
      item = { kind: "event", event_type: eventType };
    } else {
      const patternType = draft.patternType || patternRegistry[0]?.pattern_type;
      if (!patternType) throw new Error("Aucune figure n'est disponible dans le registry.");
      item = { kind: "pattern_transition", pattern_type: patternType, status: draft.status };
    }

    return {
      item,
      ...(index === 0
        ? {}
        : { within_bars: boundedIntFromText(draft.withinBars || "20", `Fenêtre étape ${index + 1}`, 1, 500) }),
    };
  }

  function parseHorizons(): number[] {
    const values = horizonsText
      .split(/[,;\s]+/)
      .map((item) => item.trim())
      .filter(Boolean)
      .map((item) => boundedIntFromText(item, "Horizon", 1, 2000));
    const unique = [...new Set(values)].sort((left, right) => left - right);
    if (unique.length === 0) throw new Error("Ajoute au moins un horizon.");
    return unique;
  }

  function buildRange(): { from?: string; to?: string } | undefined {
    const from = toIso(fromTime);
    const to = toIso(toTime);
    if (from && to && Date.parse(from) > Date.parse(to)) {
      throw new Error("La date de début doit être antérieure à la date de fin.");
    }
    if (!from && !to) return undefined;
    return { ...(from ? { from } : {}), ...(to ? { to } : {}) };
  }

  async function handleRun() {
    setError(null);
    setLoading(true);
    try {
      const horizons = parseHorizons();
      const range = buildRange();
      const occurrenceLimit = boundedIntFromText(maxOccurrences, "Maximum d'occurrences", 1, 5000);
      const payload: ForwardAnalysisRequest = {
        timeframe,
        horizons,
        first_hit_up_pct: optionalThreshold(firstHitUp, "Seuil haut"),
        first_hit_down_pct: optionalThreshold(firstHitDown, "Seuil bas"),
        persist_run: persistRun,
      };

      if (mode === "context") {
        payload.context = {
          timeframe,
          ...(range ? { range } : {}),
          anchor: buildAnchor(),
          conditions: conditions.map(buildCondition),
          max_occurrences: occurrenceLimit,
        };
      } else {
        if (sequenceSteps.length < 2) throw new Error("Une séquence nécessite au moins deux étapes.");
        payload.sequence = {
          timeframe,
          ...(range ? { range } : {}),
          steps: sequenceSteps.map(buildSequenceStep),
          final_conditions: finalConditions.map(buildCondition),
          max_occurrences: occurrenceLimit,
        };
      }

      const response = await runForwardAnalysis(payload);
      setResult(response);
      setSelectedHorizon(response.horizons.includes(20) ? 20 : response.horizons.at(-1) ?? 1);
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Analyse impossible.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card>
      <CardHeader className="gap-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
          <div>
            <CardTitle>Forward Analysis</CardTitle>
            <CardDescription>
              Observer → contextualiser → mesurer l&apos;après. Aucun trade, aucune position, aucun PnL.
            </CardDescription>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              size="sm"
              variant={mode === "context" ? "default" : "outline"}
              onClick={() => setMode("context")}
            >
              Contexte
            </Button>
            <Button
              type="button"
              size="sm"
              variant={mode === "sequence" ? "default" : "outline"}
              onClick={() => setMode("sequence")}
            >
              Séquence
            </Button>
          </div>
        </div>
        <Separator />
        <div className="grid gap-3 text-sm sm:grid-cols-2 xl:grid-cols-5">
          <MiniStat label="Timeframe" value={timeframe} />
          <MiniStat label="Indicateurs" value={String(indicatorRegistry.length)} />
          <MiniStat label="Événements" value={String(eventRegistry.length)} />
          <MiniStat label="Patterns" value={String(patternRegistry.length)} />
          <MiniStat label="Moteur" value={result?.engine_version ?? "p6.v1"} />
        </div>
      </CardHeader>

      <CardContent className="space-y-5">
        {mode === "context" ? (
          <section className="space-y-4 rounded-lg border bg-muted/10 p-4">
            <div>
              <p className="text-sm font-medium">Anchor + conditions à T</p>
              <p className="text-xs text-muted-foreground">
                L&apos;anchor est figé avant toute lecture du futur. Les conditions indicateur sont évaluées à T ; événements et patterns peuvent utiliser un lookback causal.
              </p>
            </div>

            <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
              <Field label="Type d'anchor">
                <select
                  className={SELECT_CLASS}
                  value={anchorKind}
                  onChange={(event) => setAnchorKind(event.currentTarget.value as typeof anchorKind)}
                >
                  <option value="event">Événement technique</option>
                  <option value="pattern_transition">Transition de pattern</option>
                </select>
              </Field>

              {anchorKind === "event" ? (
                <Field label="Événement" wide>
                  <select
                    className={SELECT_CLASS}
                    value={effectiveAnchorEvent}
                    onChange={(event) => setAnchorEventType(event.currentTarget.value)}
                  >
                    {eventRegistry.map((item) => (
                      <option key={item.event_type} value={item.event_type}>
                        {item.label}
                      </option>
                    ))}
                  </select>
                </Field>
              ) : (
                <>
                  <Field label="Pattern" wide>
                    <select
                      className={SELECT_CLASS}
                      value={effectiveAnchorPattern}
                      onChange={(event) => setAnchorPatternType(event.currentTarget.value)}
                    >
                      {patternRegistry.map((item) => (
                        <option key={item.pattern_type} value={item.pattern_type}>
                          {item.label}
                        </option>
                      ))}
                    </select>
                  </Field>
                  <Field label="Transition">
                    <PatternStatusSelect value={anchorPatternStatus} onChange={setAnchorPatternStatus} />
                  </Field>
                </>
              )}
            </div>

            <ConditionList
              title="Conditions"
              drafts={conditions}
              indicatorRegistry={indicatorRegistry}
              eventRegistry={eventRegistry}
              patternRegistry={patternRegistry}
              onUpdate={(id, patch) => updateCondition("context", id, patch)}
              onRemove={(id) => removeCondition("context", id)}
              onAdd={() => addCondition("context")}
            />
          </section>
        ) : (
          <section className="space-y-4 rounded-lg border bg-muted/10 p-4">
            <div>
              <p className="text-sm font-medium">Séquence causale</p>
              <p className="text-xs text-muted-foreground">
                Chaque étape doit se produire après la précédente. L&apos;anchor final est la dernière étape de la séquence.
              </p>
            </div>

            <div className="space-y-3">
              {sequenceSteps.map((step, index) => (
                <SequenceStepEditor
                  key={step.id}
                  draft={step}
                  index={index}
                  canRemove={sequenceSteps.length > 2}
                  eventRegistry={eventRegistry}
                  patternRegistry={patternRegistry}
                  onUpdate={(patch) => updateSequenceStep(step.id, patch)}
                  onRemove={() => removeSequenceStep(step.id)}
                />
              ))}
              <Button type="button" size="sm" variant="outline" onClick={addSequenceStep}>
                + Ajouter une étape
              </Button>
            </div>

            <ConditionList
              title="Conditions finales à l'anchor"
              drafts={finalConditions}
              indicatorRegistry={indicatorRegistry}
              eventRegistry={eventRegistry}
              patternRegistry={patternRegistry}
              onUpdate={(id, patch) => updateCondition("final", id, patch)}
              onRemove={(id) => removeCondition("final", id)}
              onAdd={() => addCondition("final")}
            />
          </section>
        )}

        <section className="space-y-4 rounded-lg border bg-muted/10 p-4">
          <div>
            <p className="text-sm font-medium">Mesure de l&apos;après</p>
            <p className="text-xs text-muted-foreground">
              Les horizons sont exprimés en bougies natives du timeframe sélectionné. Les séries incomplètes restent censurées et sont exclues des agrégats complets.
            </p>
          </div>

          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
            <Field label="Horizons (bougies)" wide>
              <Input
                value={horizonsText}
                onChange={(event) => setHorizonsText(event.currentTarget.value)}
                placeholder="1, 3, 5, 10, 20"
              />
            </Field>
            <Field label="First-hit haut (%)">
              <Input
                inputMode="decimal"
                value={firstHitUp}
                onChange={(event) => setFirstHitUp(event.currentTarget.value)}
                placeholder="2"
              />
            </Field>
            <Field label="First-hit bas (%)">
              <Input
                inputMode="decimal"
                value={firstHitDown}
                onChange={(event) => setFirstHitDown(event.currentTarget.value)}
                placeholder="2"
              />
            </Field>
            <Field label="Maximum occurrences">
              <Input
                inputMode="numeric"
                value={maxOccurrences}
                onChange={(event) => setMaxOccurrences(event.currentTarget.value)}
              />
            </Field>
            <Field label="Depuis (optionnel)">
              <Input
                type="datetime-local"
                value={fromTime}
                onChange={(event) => setFromTime(event.currentTarget.value)}
              />
            </Field>
            <Field label="Jusqu'à (optionnel)">
              <Input
                type="datetime-local"
                value={toTime}
                onChange={(event) => setToTime(event.currentTarget.value)}
              />
            </Field>
            <div className="flex items-end md:col-span-2">
              <label className="flex min-h-9 items-center gap-2 rounded-md border bg-background px-3 text-sm">
                <input
                  type="checkbox"
                  checked={persistRun}
                  onChange={(event) => setPersistRun(event.currentTarget.checked)}
                />
                Persister le résumé du run
              </label>
            </div>
          </div>

          {error ? (
            <div className="rounded-lg border border-destructive/40 bg-destructive/5 p-3 text-sm text-destructive">
              {error}
            </div>
          ) : null}

          <div className="flex flex-wrap items-center gap-3">
            <Button type="button" onClick={() => void handleRun()} disabled={loading || !timeframe}>
              {loading ? "Analyse…" : "Lancer l'analyse"}
            </Button>
            <span className="text-xs text-muted-foreground">
              BTCUSDC · {timeframe} · bougies closes · UTC
            </span>
          </div>
        </section>

        {result ? (
          <ForwardResults
            result={result}
            selectedHorizon={selectedHorizon}
            onSelectHorizon={setSelectedHorizon}
            selectedStatistics={selectedStatistics}
            selectedOccurrences={selectedOccurrences}
            syntheticAnchorCount={syntheticAnchorCount}
            selectedFutureSyntheticCount={selectedFutureSyntheticCount}
          />
        ) : (
          <div className="rounded-lg border border-dashed p-6 text-center text-sm text-muted-foreground">
            Configure un contexte ou une séquence, puis lance l&apos;analyse pour mesurer les outcomes futurs.
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function ConditionList({
  title,
  drafts,
  indicatorRegistry,
  eventRegistry,
  patternRegistry,
  onUpdate,
  onRemove,
  onAdd,
}: {
  title: string;
  drafts: ConditionDraft[];
  indicatorRegistry: RegistryIndicator[];
  eventRegistry: RegistryEvent[];
  patternRegistry: RegistryPattern[];
  onUpdate: (id: number, patch: Partial<ConditionDraft>) => void;
  onRemove: (id: number) => void;
  onAdd: () => void;
}) {
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">{title}</p>
        <Button type="button" size="sm" variant="outline" onClick={onAdd}>
          + Ajouter une condition
        </Button>
      </div>
      {drafts.length === 0 ? (
        <div className="rounded-md border border-dashed p-3 text-xs text-muted-foreground">
          Aucune condition supplémentaire.
        </div>
      ) : null}
      {drafts.map((draft) => (
        <ConditionEditor
          key={draft.id}
          draft={draft}
          indicatorRegistry={indicatorRegistry}
          eventRegistry={eventRegistry}
          patternRegistry={patternRegistry}
          onUpdate={(patch) => onUpdate(draft.id, patch)}
          onRemove={() => onRemove(draft.id)}
        />
      ))}
    </div>
  );
}

function ConditionEditor({
  draft,
  indicatorRegistry,
  eventRegistry,
  patternRegistry,
  onUpdate,
  onRemove,
}: {
  draft: ConditionDraft;
  indicatorRegistry: RegistryIndicator[];
  eventRegistry: RegistryEvent[];
  patternRegistry: RegistryPattern[];
  onUpdate: (patch: Partial<ConditionDraft>) => void;
  onRemove: () => void;
}) {
  const effectiveIndicator = draft.indicatorKey || preferredIndicator(indicatorRegistry, "rsi_14");
  const effectiveEvent = draft.eventType || eventRegistry[0]?.event_type || "";
  const effectivePattern = draft.patternType || patternRegistry[0]?.pattern_type || "";

  return (
    <div className="grid gap-3 rounded-md border bg-background/50 p-3 md:grid-cols-2 xl:grid-cols-6">
      <Field label="Condition">
        <select
          className={SELECT_CLASS}
          value={draft.kind}
          onChange={(event) => onUpdate({ kind: event.currentTarget.value as ConditionKind })}
        >
          <option value="indicator">Indicateur</option>
          <option value="event">Événement récent</option>
          <option value="pattern_transition">Pattern récent</option>
        </select>
      </Field>

      {draft.kind === "indicator" ? (
        <>
          <Field label="Indicateur" wide>
            <select
              className={SELECT_CLASS}
              value={effectiveIndicator}
              onChange={(event) => onUpdate({ indicatorKey: event.currentTarget.value })}
            >
              {indicatorRegistry.map((item) => (
                <option key={item.key} value={item.key}>
                  {item.label}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Opérateur">
            <select
              className={SELECT_CLASS}
              value={draft.op}
              onChange={(event) => onUpdate({ op: event.currentTarget.value as IndicatorOperator })}
            >
              {OPERATORS.map((item) => (
                <option key={item.value} value={item.value}>
                  {item.label}
                </option>
              ))}
            </select>
          </Field>
          {draft.op === "between" ? (
            <>
              <Field label="Minimum">
                <Input value={draft.minValue} onChange={(event) => onUpdate({ minValue: event.currentTarget.value })} />
              </Field>
              <Field label="Maximum">
                <Input value={draft.maxValue} onChange={(event) => onUpdate({ maxValue: event.currentTarget.value })} />
              </Field>
            </>
          ) : (
            <Field label="Valeur" wide>
              <Input value={draft.value} onChange={(event) => onUpdate({ value: event.currentTarget.value })} />
            </Field>
          )}
        </>
      ) : null}

      {draft.kind === "event" ? (
        <>
          <Field label="Événement" wide>
            <select
              className={SELECT_CLASS}
              value={effectiveEvent}
              onChange={(event) => onUpdate({ eventType: event.currentTarget.value })}
            >
              {eventRegistry.map((item) => (
                <option key={item.event_type} value={item.event_type}>
                  {item.label}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Lookback (bougies)">
            <Input
              inputMode="numeric"
              value={draft.withinPreviousBars}
              onChange={(event) => onUpdate({ withinPreviousBars: event.currentTarget.value })}
            />
          </Field>
        </>
      ) : null}

      {draft.kind === "pattern_transition" ? (
        <>
          <Field label="Pattern" wide>
            <select
              className={SELECT_CLASS}
              value={effectivePattern}
              onChange={(event) => onUpdate({ patternType: event.currentTarget.value })}
            >
              {patternRegistry.map((item) => (
                <option key={item.pattern_type} value={item.pattern_type}>
                  {item.label}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Transition">
            <PatternStatusSelect value={draft.status} onChange={(status) => onUpdate({ status })} />
          </Field>
          <Field label="Lookback">
            <Input
              inputMode="numeric"
              value={draft.withinPreviousBars}
              onChange={(event) => onUpdate({ withinPreviousBars: event.currentTarget.value })}
            />
          </Field>
          <Field label="Qualité min.">
            <Input
              inputMode="decimal"
              value={draft.minQualityScore}
              onChange={(event) => onUpdate({ minQualityScore: event.currentTarget.value })}
            />
          </Field>
        </>
      ) : null}

      <div className="flex items-end">
        <Button type="button" size="sm" variant="ghost" onClick={onRemove}>
          Supprimer
        </Button>
      </div>
    </div>
  );
}

function SequenceStepEditor({
  draft,
  index,
  canRemove,
  eventRegistry,
  patternRegistry,
  onUpdate,
  onRemove,
}: {
  draft: SequenceStepDraft;
  index: number;
  canRemove: boolean;
  eventRegistry: RegistryEvent[];
  patternRegistry: RegistryPattern[];
  onUpdate: (patch: Partial<SequenceStepDraft>) => void;
  onRemove: () => void;
}) {
  const effectiveEvent = draft.eventType || eventRegistry[0]?.event_type || "";
  const effectivePattern = draft.patternType || patternRegistry[0]?.pattern_type || "";

  return (
    <div className="grid gap-3 rounded-md border bg-background/50 p-3 md:grid-cols-2 xl:grid-cols-6">
      <div className="flex items-center gap-2 xl:col-span-1">
        <span className="flex h-7 w-7 items-center justify-center rounded-full border text-xs font-medium">
          {index + 1}
        </span>
        <span className="text-xs text-muted-foreground">{index === 0 ? "Départ" : "Après"}</span>
      </div>
      <Field label="Type">
        <select
          className={SELECT_CLASS}
          value={draft.kind}
          onChange={(event) => onUpdate({ kind: event.currentTarget.value as SequenceStepDraft["kind"] })}
        >
          <option value="event">Événement</option>
          <option value="pattern_transition">Pattern</option>
        </select>
      </Field>
      {draft.kind === "event" ? (
        <Field label="Événement" wide>
          <select
            className={SELECT_CLASS}
            value={effectiveEvent}
            onChange={(event) => onUpdate({ eventType: event.currentTarget.value })}
          >
            {eventRegistry.map((item) => (
              <option key={item.event_type} value={item.event_type}>
                {item.label}
              </option>
            ))}
          </select>
        </Field>
      ) : (
        <>
          <Field label="Pattern" wide>
            <select
              className={SELECT_CLASS}
              value={effectivePattern}
              onChange={(event) => onUpdate({ patternType: event.currentTarget.value })}
            >
              {patternRegistry.map((item) => (
                <option key={item.pattern_type} value={item.pattern_type}>
                  {item.label}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Transition">
            <PatternStatusSelect value={draft.status} onChange={(status) => onUpdate({ status })} />
          </Field>
        </>
      )}
      {index > 0 ? (
        <Field label="Dans ≤ N bougies">
          <Input
            inputMode="numeric"
            value={draft.withinBars}
            onChange={(event) => onUpdate({ withinBars: event.currentTarget.value })}
          />
        </Field>
      ) : null}
      <div className="flex items-end">
        {canRemove ? (
          <Button type="button" size="sm" variant="ghost" onClick={onRemove}>
            Supprimer
          </Button>
        ) : null}
      </div>
    </div>
  );
}


function PatternStatusSelect({
  value,
  onChange,
}: {
  value: PatternStatus;
  onChange: (value: PatternStatus) => void;
}) {
  return (
    <select
      className={SELECT_CLASS}
      value={value}
      onChange={(event) => onChange(event.currentTarget.value as PatternStatus)}
    >
      {PATTERN_STATUSES.map((item) => (
        <option key={item.value} value={item.value}>
          {item.label}
        </option>
      ))}
    </select>
  );
}

function ForwardResults({
  result,
  selectedHorizon,
  onSelectHorizon,
  selectedStatistics,
  selectedOccurrences,
  syntheticAnchorCount,
  selectedFutureSyntheticCount,
}: {
  result: ForwardAnalysisResponse;
  selectedHorizon: number;
  onSelectHorizon: (value: number) => void;
  selectedStatistics: HorizonStatistics | null;
  selectedOccurrences: Array<{
    occurrence: ForwardAnalysisResponse["occurrences"][number];
    outcome: HorizonOutcome | null;
  }>;
  syntheticAnchorCount: number;
  selectedFutureSyntheticCount: number;
}) {
  const sampleMessage =
    result.anchor_count < 30
      ? "Échantillon faible : lecture descriptive uniquement."
      : result.anchor_count < 100
        ? "Échantillon limité : interpréter moyenne et taux avec prudence."
        : null;

  const displayOccurrences = selectedOccurrences.slice(0, MAX_OCCURRENCE_ROWS);

  return (
    <section className="space-y-4 rounded-lg border p-4">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <p className="text-sm font-medium">Résultats · {result.query_kind}</p>
          <p className="text-xs text-muted-foreground">
            {result.anchor_count.toLocaleString("fr-FR")} anchors · {result.symbol} · {result.timeframe}
            {result.run_key ? ` · run ${result.run_key}` : " · run non persisté"}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {result.horizons.map((horizon) => (
            <Button
              key={horizon}
              type="button"
              size="sm"
              variant={selectedHorizon === horizon ? "default" : "outline"}
              onClick={() => onSelectHorizon(horizon)}
            >
              H{horizon}
            </Button>
          ))}
        </div>
      </div>

      {sampleMessage ? (
        <div className="rounded-lg border border-amber-500/40 bg-amber-500/5 p-3 text-sm">
          {sampleMessage} n = {result.anchor_count}.
        </div>
      ) : null}

      {selectedStatistics ? (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 2xl:grid-cols-8">
            <ResultMetric label="n complet" value={`${selectedStatistics.complete_occurrences}/${selectedStatistics.total_occurrences}`} />
            <ResultMetric label="Moyenne" value={formatPct(selectedStatistics.mean_return_pct)} />
            <ResultMetric label="Médiane" value={formatPct(selectedStatistics.median_return_pct)} />
            <ResultMetric label="P25" value={formatPct(selectedStatistics.p25_return_pct)} />
            <ResultMetric label="P75" value={formatPct(selectedStatistics.p75_return_pct)} />
            <ResultMetric label="Excursion haute moy." value={formatPct(selectedStatistics.mean_max_upside_pct)} />
            <ResultMetric label="Excursion basse moy." value={formatPct(selectedStatistics.mean_max_downside_pct)} />
            <ResultMetric
              label="Positifs / négatifs"
              value={`${selectedStatistics.positive_returns} / ${selectedStatistics.negative_returns}`}
            />
          </div>

          <div className="grid gap-3 lg:grid-cols-3">
            <div className="rounded-md border bg-muted/10 p-3">
              <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">First-hit</p>
              <div className="mt-2 flex flex-wrap gap-2 text-sm">
                <CountPill label="Haut" value={selectedStatistics.first_hit_counts.up ?? 0} />
                <CountPill label="Bas" value={selectedStatistics.first_hit_counts.down ?? 0} />
                <CountPill label="Ambigu" value={selectedStatistics.first_hit_counts.ambiguous_same_candle ?? 0} />
                <CountPill label="Aucun" value={selectedStatistics.first_hit_counts.none ?? 0} />
              </div>
            </div>
            <div className="rounded-md border bg-muted/10 p-3">
              <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Censure</p>
              <p className="mt-2 text-sm font-medium tabular-nums">
                {selectedStatistics.incomplete_occurrences.toLocaleString("fr-FR")} incomplète(s)
              </p>
              <p className="mt-1 text-xs text-muted-foreground">
                Exclues des agrégats de rendement de cet horizon.
              </p>
            </div>
            <div className="rounded-md border bg-muted/10 p-3">
              <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Provenance</p>
              <p className="mt-2 text-sm font-medium tabular-nums">
                {syntheticAnchorCount} anchor(s) proxy · {selectedFutureSyntheticCount} futur(s) avec proxy
              </p>
              <p className="mt-1 text-xs text-muted-foreground">
                Les données synthétiques restent visibles, jamais silencieusement fusionnées.
              </p>
            </div>
          </div>
        </>
      ) : null}

      <div className="overflow-x-auto rounded-md border">
        <table className="w-full min-w-[1050px] text-left text-sm">
          <thead className="bg-muted/40 text-xs text-muted-foreground">
            <tr>
              <th className="px-3 py-2 font-medium">Anchor</th>
              <th className="px-3 py-2 font-medium">Close T</th>
              <th className="px-3 py-2 font-medium">Rendement H</th>
              <th className="px-3 py-2 font-medium">Excursion haute</th>
              <th className="px-3 py-2 font-medium">Excursion basse</th>
              <th className="px-3 py-2 font-medium">First-hit</th>
              <th className="px-3 py-2 font-medium">Complétude</th>
              <th className="px-3 py-2 font-medium">Provenance</th>
            </tr>
          </thead>
          <tbody>
            {displayOccurrences.map(({ occurrence, outcome }) => (
              <tr key={occurrence.occurrence_key} className="border-t align-top">
                <td className="px-3 py-2 tabular-nums">{formatDate(occurrence.anchor_time)}</td>
                <td className="px-3 py-2 tabular-nums">{formatPrice(occurrence.reference_close)}</td>
                <td className="px-3 py-2 tabular-nums">{formatPct(outcome?.forward_return_pct)}</td>
                <td className="px-3 py-2 tabular-nums">
                  {formatPct(outcome?.max_upside_pct)}
                  {outcome?.time_to_max_upside_bars != null ? (
                    <span className="ml-1 text-xs text-muted-foreground">@{outcome.time_to_max_upside_bars}</span>
                  ) : null}
                </td>
                <td className="px-3 py-2 tabular-nums">
                  {formatPct(outcome?.max_downside_pct)}
                  {outcome?.time_to_max_downside_bars != null ? (
                    <span className="ml-1 text-xs text-muted-foreground">@{outcome.time_to_max_downside_bars}</span>
                  ) : null}
                </td>
                <td className="px-3 py-2">
                  {firstHitLabel(outcome?.first_hit ?? null)}
                  {outcome?.first_hit_bars != null ? (
                    <span className="ml-1 text-xs text-muted-foreground">@{outcome.first_hit_bars}</span>
                  ) : null}
                </td>
                <td className="px-3 py-2">
                  {outcome?.complete ? (
                    <span>Complet · {outcome.available_bars} bars</span>
                  ) : (
                    <span>
                      {incompleteReasonLabel(outcome?.incomplete_reason ?? null)} · {outcome?.available_bars ?? 0} bars
                    </span>
                  )}
                </td>
                <td className="px-3 py-2">
                  <div>{occurrence.candle_provenance === "synthetic_proxy" ? "Anchor proxy" : "Anchor native"}</div>
                  {outcome?.future_contains_synthetic ? (
                    <div className="text-xs text-muted-foreground">Futur contient proxy</div>
                  ) : null}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {selectedOccurrences.length > MAX_OCCURRENCE_ROWS ? (
        <p className="text-xs text-muted-foreground">
          {MAX_OCCURRENCE_ROWS.toLocaleString("fr-FR")} occurrences affichées sur {selectedOccurrences.length.toLocaleString("fr-FR")}. La pagination complète est réservée au hardening P8.
        </p>
      ) : null}

      {displayOccurrences.length === 0 ? (
        <div className="rounded-md border border-dashed p-4 text-center text-sm text-muted-foreground">
          Aucune occurrence pour cette définition.
        </div>
      ) : null}
    </section>
  );
}

function Field({
  label,
  children,
  wide = false,
}: {
  label: string;
  children: ReactNode;
  wide?: boolean;
}) {
  return (
    <div className={wide ? "space-y-1.5 xl:col-span-2" : "space-y-1.5"}>
      <Label className="text-xs text-muted-foreground">{label}</Label>
      {children}
    </div>
  );
}

function MiniStat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border bg-muted/10 p-3">
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="mt-1 font-medium tabular-nums">{value}</p>
    </div>
  );
}

function ResultMetric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border bg-muted/10 p-3">
      <p className="text-[11px] text-muted-foreground">{label}</p>
      <p className="mt-1 text-sm font-medium tabular-nums">{value}</p>
    </div>
  );
}

function CountPill({ label, value }: { label: string; value: number }) {
  return (
    <span className="rounded-md border bg-background px-2 py-1 tabular-nums">
      {label} {value}
    </span>
  );
}
