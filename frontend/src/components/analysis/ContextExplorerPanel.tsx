"use client";

import { useEffect, useMemo, useState, type ReactNode } from "react";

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
import {
  archiveDefinition,
  compareRuns,
  createDefinition,
  duplicateDefinition,
  getDefinition,
  getStoredRun,
  listDefinitionRevisions,
  listDefinitions,
  listRuns,
  reviseDefinition,
  runDefinition,
} from "@/lib/context-explorer/api";
import type {
  AnalysisDefinition,
  AnalysisDefinitionListItem,
  AnalysisDefinitionPayload,
  AnalysisDefinitionRevision,
  AnalysisRunListItem,
  DefinitionStateFilter,
  RunComparisonHorizonEntry,
  RunComparisonResponse,
  StoredAnalysisRun,
} from "@/lib/context-explorer/types";
import type { ForwardAnalysisResponse } from "@/lib/forward-analysis/types";

type ContextExplorerPanelProps = {
  timeframe: string;
  onLoadRevision: (revision: AnalysisDefinitionRevision) => void;
  onNewDraft: () => void;
  onFocusOccurrence: (anchorTime: string) => void;
};

const SELECT_CLASS =
  "h-9 w-full rounded-md border border-input bg-background px-3 text-sm shadow-xs outline-none focus-visible:border-ring focus-visible:ring-[3px] focus-visible:ring-ring/50 disabled:cursor-not-allowed disabled:opacity-50";

function formatDate(value: string): string {
  return new Intl.DateTimeFormat("fr-FR", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "UTC",
  }).format(new Date(value));
}

function formatPct(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) return "—";
  return `${new Intl.NumberFormat("fr-FR", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
    signDisplay: "always",
  }).format(value)} %`;
}

function shortKey(value: string | null | undefined): string {
  if (!value) return "—";
  return value.length > 12 ? `${value.slice(0, 8)}…` : value;
}

function queryKindLabel(value: string): string {
  if (value === "sequence") return "Séquence";
  if (value === "context") return "Contexte";
  if (value === "anchors") return "Anchors manuels";
  return value;
}

function provenanceLabel(value: string): string {
  if (value === "native_only") return "Native";
  if (value === "synthetic_only") return "Proxy";
  return "Toutes";
}

function comparisonWarningLabel(value: string): string {
  const labels: Record<string, string> = {
    "timeframes differ": "Les timeframes diffèrent.",
    "query kinds differ": "Les types de requête diffèrent.",
    "forward engine versions differ": "Les versions du moteur forward diffèrent.",
    "indicator registry versions differ": "Les versions du registry indicateurs diffèrent.",
    "event registry versions differ": "Les versions du registry événements diffèrent.",
    "pattern registry versions differ": "Les versions du registry patterns diffèrent.",
    "anchor provenance filters differ": "Les filtres de provenance des anchors diffèrent.",
    "runs have no common horizons": "Les runs n'ont aucun horizon commun.",
  };
  return labels[value] ?? value;
}

function payloadFromStoredRun(
  run: StoredAnalysisRun,
  name: string,
  description: string | null,
): AnalysisDefinitionPayload {
  const base: AnalysisDefinitionPayload = {
    name,
    description,
    timeframe: run.timeframe,
    horizons: run.horizons,
    first_hit_up_pct: run.thresholds.first_hit_up_pct ?? undefined,
    first_hit_down_pct: run.thresholds.first_hit_down_pct ?? undefined,
    anchor_provenance_filter: run.anchor_provenance_filter,
  };
  if (run.query_kind === "context") {
    return { ...base, context: run.definition as AnalysisDefinitionPayload["context"] };
  }
  if (run.query_kind === "sequence") {
    return { ...base, sequence: run.definition as AnalysisDefinitionPayload["sequence"] };
  }
  throw new Error(`Le run ${run.run_key} (${run.query_kind}) ne peut pas devenir une définition P7A.`);
}

export function ContextExplorerPanel({
  timeframe,
  onLoadRevision,
  onNewDraft,
  onFocusOccurrence,
}: ContextExplorerPanelProps) {
  const [definitionState, setDefinitionState] = useState<DefinitionStateFilter>("active");
  const [definitions, setDefinitions] = useState<AnalysisDefinitionListItem[]>([]);
  const [definitionTotal, setDefinitionTotal] = useState(0);
  const [selectedDefinitionKey, setSelectedDefinitionKey] = useState<string | null>(null);
  const [definition, setDefinition] = useState<AnalysisDefinition | null>(null);
  const [revisions, setRevisions] = useState<AnalysisDefinitionRevision[]>([]);
  const [selectedRevisionNumber, setSelectedRevisionNumber] = useState<number | null>(null);
  const [runs, setRuns] = useState<AnalysisRunListItem[]>([]);
  const [runTotal, setRunTotal] = useState(0);
  const [selectedRunKeys, setSelectedRunKeys] = useState<Set<string>>(new Set());
  const [comparison, setComparison] = useState<RunComparisonResponse | null>(null);
  const [comparisonHorizon, setComparisonHorizon] = useState<number | null>(null);
  const [executedResult, setExecutedResult] = useState<ForwardAnalysisResponse | null>(null);
  const [preparedRunKey, setPreparedRunKey] = useState<string | null>(null);
  const [saveName, setSaveName] = useState("");
  const [saveDescription, setSaveDescription] = useState("");
  const [loadingDefinitions, setLoadingDefinitions] = useState(true);
  const [loadingRuns, setLoadingRuns] = useState(true);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const selectedRevision = useMemo(
    () => revisions.find((item) => item.revision === selectedRevisionNumber) ?? definition?.revision ?? null,
    [definition, revisions, selectedRevisionNumber],
  );

  const comparedHorizon = useMemo(
    () => comparison?.horizons.find((item) => item.horizon === comparisonHorizon) ?? null,
    [comparison, comparisonHorizon],
  );

  async function refreshDefinitions(preferredKey?: string | null) {
    setLoadingDefinitions(true);
    try {
      const response = await listDefinitions({ timeframe, state: definitionState, limit: 100 });
      setDefinitions(response.items);
      setDefinitionTotal(response.total);
      const key = preferredKey !== undefined ? preferredKey : selectedDefinitionKey;
      if (key && !response.items.some((item) => item.definition_key === key)) {
        setSelectedDefinitionKey(null);
        setDefinition(null);
        setRevisions([]);
        setSelectedRevisionNumber(null);
      }
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Impossible de charger les définitions.");
    } finally {
      setLoadingDefinitions(false);
    }
  }

  async function refreshRuns() {
    setLoadingRuns(true);
    try {
      const response = await listRuns({ timeframe, limit: 100 });
      setRuns(response.items);
      setRunTotal(response.total);
      setSelectedRunKeys((current) => {
        const available = new Set(response.items.map((item) => item.run_key));
        return new Set([...current].filter((key) => available.has(key)));
      });
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Impossible de charger les runs.");
    } finally {
      setLoadingRuns(false);
    }
  }

  async function loadDefinition(key: string, revisionNumber?: number) {
    setBusyAction("load-definition");
    setError(null);
    try {
      const [detail, history] = await Promise.all([
        getDefinition(key),
        listDefinitionRevisions(key),
      ]);
      setSelectedDefinitionKey(key);
      setDefinition(detail);
      setRevisions(history.revisions);
      setSelectedRevisionNumber(revisionNumber ?? detail.current_revision);
      setExecutedResult(null);
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Définition introuvable.");
    } finally {
      setBusyAction(null);
    }
  }

  useEffect(() => {
    let cancelled = false;
    async function initialize() {
      try {
        const [definitionResponse, runResponse] = await Promise.all([
          listDefinitions({ timeframe, state: definitionState, limit: 100 }),
          listRuns({ timeframe, limit: 100 }),
        ]);
        if (cancelled) return;
        setDefinitions(definitionResponse.items);
        setDefinitionTotal(definitionResponse.total);
        setRuns(runResponse.items);
        setRunTotal(runResponse.total);
        setError(null);
      } catch (reason: unknown) {
        if (cancelled) return;
        setError(reason instanceof Error ? reason.message : "Initialisation du Context Explorer impossible.");
      } finally {
        if (!cancelled) {
          setLoadingDefinitions(false);
          setLoadingRuns(false);
        }
      }
    }
    void initialize();
    return () => {
      cancelled = true;
    };
  }, [definitionState, timeframe]);

  function handleDefinitionStateChange(value: DefinitionStateFilter) {
    setDefinitionState(value);
    setSelectedDefinitionKey(null);
    setDefinition(null);
    setRevisions([]);
    setSelectedRevisionNumber(null);
    setLoadingDefinitions(true);
  }

  function toggleRun(runKey: string) {
    setSelectedRunKeys((current) => {
      const next = new Set(current);
      if (next.has(runKey)) {
        next.delete(runKey);
        return next;
      }
      if (next.size >= 8) {
        setError("La comparaison accepte au maximum 8 runs.");
        return current;
      }
      next.add(runKey);
      return next;
    });
  }

  async function handleExecuteRevision() {
    if (!definition || !selectedRevision) return;
    setBusyAction("run-definition");
    setError(null);
    try {
      const response = await runDefinition(definition.definition_key, selectedRevision.revision);
      setExecutedResult(response.result);
      await refreshRuns();
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Exécution impossible.");
    } finally {
      setBusyAction(null);
    }
  }

  async function handleDuplicateRevision() {
    if (!definition || !selectedRevision) return;
    setBusyAction("duplicate-definition");
    setError(null);
    try {
      const duplicate = await duplicateDefinition(definition.definition_key, {
        revision: selectedRevision.revision,
      });
      await refreshDefinitions(duplicate.definition_key);
      await loadDefinition(duplicate.definition_key);
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Duplication impossible.");
    } finally {
      setBusyAction(null);
    }
  }

  async function handleArchiveToggle() {
    if (!definition) return;
    setBusyAction("archive-definition");
    setError(null);
    try {
      const next = await archiveDefinition(definition.definition_key, !definition.is_archived);
      setDefinition(next);
      await refreshDefinitions(next.is_archived && definitionState === "active" ? null : next.definition_key);
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Archivage impossible.");
    } finally {
      setBusyAction(null);
    }
  }

  function prepareRun(run: AnalysisRunListItem) {
    setPreparedRunKey(run.run_key);
    setSaveName(`Analyse ${queryKindLabel(run.query_kind).toLowerCase()} · ${formatDate(run.created_at)}`);
    setSaveDescription(`Créée depuis le run ${run.run_key}.`);
    setError(null);
  }

  async function handleCreateFromRun() {
    if (!preparedRunKey || !saveName.trim()) {
      setError("Prépare un run et renseigne un nom de définition.");
      return;
    }
    setBusyAction("create-from-run");
    setError(null);
    try {
      const run = await getStoredRun(preparedRunKey);
      const created = await createDefinition(
        payloadFromStoredRun(run, saveName.trim(), saveDescription.trim() || null),
      );
      setPreparedRunKey(null);
      setSaveName("");
      setSaveDescription("");
      await refreshDefinitions(created.definition_key);
      await loadDefinition(created.definition_key);
      await refreshRuns();
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Sauvegarde impossible.");
    } finally {
      setBusyAction(null);
    }
  }

  async function handleRevisionFromRun() {
    if (!preparedRunKey || !definition) {
      setError("Sélectionne une définition et prépare un run.");
      return;
    }
    setBusyAction("revise-from-run");
    setError(null);
    try {
      const run = await getStoredRun(preparedRunKey);
      const payload = payloadFromStoredRun(run, definition.name, definition.description);
      const revised = await reviseDefinition(definition.definition_key, {
        ...payload,
        expected_revision: definition.current_revision,
      });
      setPreparedRunKey(null);
      setSaveName("");
      setSaveDescription("");
      await refreshDefinitions(revised.definition_key);
      await loadDefinition(revised.definition_key, revised.current_revision);
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Création de révision impossible.");
    } finally {
      setBusyAction(null);
    }
  }

  async function handleCompare() {
    if (selectedRunKeys.size < 2) {
      setError("Sélectionne au moins 2 runs à comparer.");
      return;
    }
    setBusyAction("compare-runs");
    setError(null);
    try {
      const response = await compareRuns([...selectedRunKeys]);
      setComparison(response);
      setComparisonHorizon(response.comparable_horizons.at(-1) ?? null);
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Comparaison impossible.");
    } finally {
      setBusyAction(null);
    }
  }

  return (
    <Card>
      <CardHeader className="gap-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
          <div>
            <CardTitle>Context Explorer</CardTitle>
            <CardDescription>
              Sauvegarder, versionner, rejouer et comparer des analyses descriptives sans les transformer en stratégie.
            </CardDescription>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button type="button" size="sm" variant="outline" onClick={onNewDraft}>
              Nouveau brouillon
            </Button>
            <Button type="button" size="sm" variant="outline" onClick={() => void refreshDefinitions()}>
              {loadingDefinitions ? "Définitions…" : "Actualiser définitions"}
            </Button>
            <Button type="button" size="sm" variant="outline" onClick={() => void refreshRuns()}>
              {loadingRuns ? "Runs…" : "Actualiser runs"}
            </Button>
          </div>
        </div>
        <Separator />
        <div className="grid gap-3 sm:grid-cols-3">
          <MiniStat label="Timeframe" value={timeframe} />
          <MiniStat label="Définitions" value={definitionTotal.toLocaleString("fr-FR")} />
          <MiniStat label="Runs" value={runTotal.toLocaleString("fr-FR")} />
        </div>
      </CardHeader>

      <CardContent className="space-y-6">
        {error ? (
          <div className="rounded-lg border border-destructive/40 bg-destructive/5 p-3 text-sm text-destructive">
            {error}
          </div>
        ) : null}

        <section className="grid gap-4 xl:grid-cols-[minmax(280px,0.8fr)_minmax(0,1.5fr)]">
          <div className="space-y-3 rounded-lg border p-4">
            <div className="flex items-end gap-3">
              <div className="min-w-0 flex-1 space-y-1.5">
                <Label className="text-xs text-muted-foreground">Bibliothèque</Label>
                <select
                  className={SELECT_CLASS}
                  value={definitionState}
                  onChange={(event) => handleDefinitionStateChange(event.currentTarget.value as DefinitionStateFilter)}
                >
                  <option value="active">Actives</option>
                  <option value="archived">Archivées</option>
                  <option value="all">Toutes</option>
                </select>
              </div>
            </div>

            <div className="max-h-[430px] space-y-2 overflow-auto pr-1">
              {definitions.map((item) => (
                <button
                  key={item.definition_key}
                  type="button"
                  className={`w-full rounded-md border p-3 text-left transition ${
                    selectedDefinitionKey === item.definition_key ? "bg-muted" : "bg-background hover:bg-muted/40"
                  }`}
                  onClick={() => void loadDefinition(item.definition_key)}
                >
                  <div className="flex items-start justify-between gap-2">
                    <span className="font-medium">{item.name}</span>
                    <span className="text-xs text-muted-foreground">r{item.current_revision}</span>
                  </div>
                  <div className="mt-1 flex flex-wrap gap-x-2 text-xs text-muted-foreground">
                    <span>{queryKindLabel(item.query_kind)}</span>
                    <span>{item.timeframe}</span>
                    {item.is_archived ? <span>archivée</span> : null}
                  </div>
                  {item.description ? (
                    <p className="mt-2 line-clamp-2 text-xs text-muted-foreground">{item.description}</p>
                  ) : null}
                </button>
              ))}
              {!loadingDefinitions && definitions.length === 0 ? (
                <div className="rounded-md border border-dashed p-4 text-center text-sm text-muted-foreground">
                  Aucune définition {definitionState === "active" ? "active" : "dans ce filtre"} sur {timeframe}.
                </div>
              ) : null}
            </div>
          </div>

          <div className="space-y-4 rounded-lg border p-4">
            {definition && selectedRevision ? (
              <>
                <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
                  <div>
                    <p className="text-base font-medium">{definition.name}</p>
                    <p className="text-xs text-muted-foreground">
                      {queryKindLabel(definition.query_kind)} · {definition.timeframe} · {provenanceLabel(selectedRevision.anchor_provenance_filter)} · mise à jour {formatDate(definition.updated_at)}
                    </p>
                    {definition.parent_definition_key ? (
                      <p className="mt-1 text-xs text-muted-foreground">
                        Copie de {shortKey(definition.parent_definition_key)} · rev. {definition.parent_revision}
                      </p>
                    ) : null}
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Button type="button" size="sm" variant="outline" onClick={() => onLoadRevision(selectedRevision)}>
                      Charger dans le builder
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      onClick={() => void handleExecuteRevision()}
                      disabled={busyAction === "run-definition"}
                    >
                      {busyAction === "run-definition" ? "Exécution…" : "Exécuter cette révision"}
                    </Button>
                    <Button type="button" size="sm" variant="outline" onClick={() => void handleDuplicateRevision()}>
                      Dupliquer
                    </Button>
                    <Button type="button" size="sm" variant="outline" onClick={() => void handleArchiveToggle()}>
                      {definition.is_archived ? "Réactiver" : "Archiver"}
                    </Button>
                  </div>
                </div>

                <div className="flex flex-wrap gap-2">
                  {revisions.map((revision) => (
                    <Button
                      key={revision.revision}
                      type="button"
                      size="sm"
                      variant={revision.revision === selectedRevision.revision ? "default" : "outline"}
                      onClick={() => setSelectedRevisionNumber(revision.revision)}
                    >
                      r{revision.revision}
                    </Button>
                  ))}
                </div>

                <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
                  <MiniStat label="Révision" value={`r${selectedRevision.revision}`} />
                  <MiniStat label="Horizons" value={selectedRevision.horizons.join(", ")} />
                  <MiniStat
                    label="First-hit"
                    value={
                      selectedRevision.thresholds.first_hit_up_pct == null
                        ? "désactivé"
                        : `+${selectedRevision.thresholds.first_hit_up_pct} / -${selectedRevision.thresholds.first_hit_down_pct} %`
                    }
                  />
                  <MiniStat
                    label="Registries"
                    value={`${selectedRevision.indicator_registry_version} · ${selectedRevision.event_registry_version} · ${selectedRevision.pattern_registry_version}`}
                  />
                </div>

                <details className="rounded-md border bg-muted/10 p-3">
                  <summary className="cursor-pointer text-sm font-medium">Définition exacte de la révision</summary>
                  <pre className="mt-3 max-h-72 overflow-auto whitespace-pre-wrap text-xs text-muted-foreground">
                    {JSON.stringify(selectedRevision.definition, null, 2)}
                  </pre>
                </details>
              </>
            ) : (
              <div className="flex min-h-64 items-center justify-center text-center text-sm text-muted-foreground">
                Sélectionne une définition pour parcourir ses révisions et la rejouer.
              </div>
            )}
          </div>
        </section>

        {executedResult ? (
          <ExecutionResult result={executedResult} onFocusOccurrence={onFocusOccurrence} />
        ) : null}

        <section className="space-y-4 rounded-lg border p-4">
          <div>
            <p className="text-sm font-medium">Runs récents · source de sauvegarde et de révision</p>
            <p className="text-xs text-muted-foreground">
              Un run P6B persiste exactement la définition réellement exécutée. Prépare-le pour créer une définition ou une nouvelle révision.
            </p>
          </div>

          <div className="overflow-x-auto rounded-md border">
            <table className="w-full min-w-[900px] text-left text-sm">
              <thead className="bg-muted/40 text-xs text-muted-foreground">
                <tr>
                  <th className="px-3 py-2">Comparer</th>
                  <th className="px-3 py-2">Run</th>
                  <th className="px-3 py-2">Type</th>
                  <th className="px-3 py-2">n</th>
                  <th className="px-3 py-2">Horizons</th>
                  <th className="px-3 py-2">Provenance</th>
                  <th className="px-3 py-2">Définition liée</th>
                  <th className="px-3 py-2">Créé</th>
                  <th className="px-3 py-2">Action</th>
                </tr>
              </thead>
              <tbody>
                {runs.map((run) => (
                  <tr key={run.run_key} className="border-t">
                    <td className="px-3 py-2">
                      <input
                        type="checkbox"
                        checked={selectedRunKeys.has(run.run_key)}
                        onChange={() => toggleRun(run.run_key)}
                        aria-label={`Comparer ${run.run_key}`}
                      />
                    </td>
                    <td className="px-3 py-2 font-mono text-xs" title={run.run_key}>{shortKey(run.run_key)}</td>
                    <td className="px-3 py-2">{queryKindLabel(run.query_kind)}</td>
                    <td className="px-3 py-2 tabular-nums">{run.anchor_count}</td>
                    <td className="px-3 py-2">{run.horizons.join(", ")}</td>
                    <td className="px-3 py-2">{provenanceLabel(run.anchor_provenance_filter)}</td>
                    <td className="px-3 py-2 text-xs">
                      {run.saved_definition_key ? `${shortKey(run.saved_definition_key)} · r${run.saved_definition_revision}` : "—"}
                    </td>
                    <td className="px-3 py-2 text-xs">{formatDate(run.created_at)}</td>
                    <td className="px-3 py-2">
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        disabled={run.query_kind !== "context" && run.query_kind !== "sequence"}
                        onClick={() => prepareRun(run)}
                      >
                        Préparer
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {runs.length === 0 && !loadingRuns ? (
            <div className="rounded-md border border-dashed p-4 text-center text-sm text-muted-foreground">
              Aucun run persisté sur {timeframe}. Lance une analyse P6B avec « Persister le résumé du run » activé.
            </div>
          ) : null}

          {preparedRunKey ? (
            <div className="space-y-3 rounded-lg border bg-muted/10 p-4">
              <div>
                <p className="text-sm font-medium">Run préparé : {shortKey(preparedRunKey)}</p>
                <p className="text-xs text-muted-foreground">
                  Crée une nouvelle définition, ou utilise exactement ce run comme prochaine révision de la définition sélectionnée.
                </p>
              </div>
              <div className="grid gap-3 md:grid-cols-2">
                <Field label="Nom pour une nouvelle définition">
                  <Input value={saveName} onChange={(event) => setSaveName(event.currentTarget.value)} />
                </Field>
                <Field label="Description">
                  <Input value={saveDescription} onChange={(event) => setSaveDescription(event.currentTarget.value)} />
                </Field>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button type="button" onClick={() => void handleCreateFromRun()} disabled={busyAction === "create-from-run"}>
                  Créer une définition
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  disabled={!definition || definition.is_archived || busyAction === "revise-from-run"}
                  onClick={() => void handleRevisionFromRun()}
                >
                  Nouvelle révision de {definition?.name ?? "la définition sélectionnée"}
                </Button>
                <Button type="button" variant="ghost" onClick={() => setPreparedRunKey(null)}>
                  Annuler
                </Button>
              </div>
            </div>
          ) : null}
        </section>

        <section className="space-y-4 rounded-lg border p-4">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
            <div>
              <p className="text-sm font-medium">Comparaison descriptive des runs</p>
              <p className="text-xs text-muted-foreground">
                2 à 8 runs. Les horizons sont alignés par intersection ; aucun score ni classement n&apos;est calculé.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs text-muted-foreground">{selectedRunKeys.size} sélectionné(s)</span>
              <Button type="button" onClick={() => void handleCompare()} disabled={selectedRunKeys.size < 2 || busyAction === "compare-runs"}>
                {busyAction === "compare-runs" ? "Comparaison…" : "Comparer"}
              </Button>
              <Button type="button" variant="outline" onClick={() => setSelectedRunKeys(new Set())}>
                Effacer
              </Button>
            </div>
          </div>

          {comparison ? (
            <ComparisonView
              comparison={comparison}
              selectedHorizon={comparisonHorizon}
              selectedGroup={comparedHorizon}
              onSelectHorizon={setComparisonHorizon}
            />
          ) : (
            <div className="rounded-md border border-dashed p-4 text-center text-sm text-muted-foreground">
              Coche au moins deux runs dans le tableau ci-dessus pour comparer leurs mesures sur les horizons communs.
            </div>
          )}
        </section>
      </CardContent>
    </Card>
  );
}

function ExecutionResult({
  result,
  onFocusOccurrence,
}: {
  result: ForwardAnalysisResponse;
  onFocusOccurrence: (anchorTime: string) => void;
}) {
  const horizon = result.horizons.at(-1) ?? 1;
  const statistics = result.statistics.find((item) => item.horizon === horizon) ?? null;
  return (
    <section className="space-y-4 rounded-lg border bg-muted/10 p-4">
      <div className="flex flex-col gap-2 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <p className="text-sm font-medium">Résultat de la révision exécutée</p>
          <p className="text-xs text-muted-foreground">
            run {shortKey(result.run_key)} · {result.anchor_count} occurrence(s) · horizon affiché H{horizon}
          </p>
        </div>
        {result.anchor_count < 20 ? (
          <span className="rounded-md border border-amber-500/40 bg-amber-500/10 px-2 py-1 text-xs">
            Échantillon faible : n={result.anchor_count}
          </span>
        ) : null}
      </div>
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
        <MiniStat label="Complètes" value={String(statistics?.complete_occurrences ?? 0)} />
        <MiniStat label="Censurées" value={String(statistics?.incomplete_occurrences ?? 0)} />
        <MiniStat label="Moyenne" value={formatPct(statistics?.mean_return_pct)} />
        <MiniStat label="Médiane" value={formatPct(statistics?.median_return_pct)} />
        <MiniStat label="P25 / P75" value={`${formatPct(statistics?.p25_return_pct)} · ${formatPct(statistics?.p75_return_pct)}`} />
      </div>
      <div className="overflow-x-auto rounded-md border bg-background">
        <table className="w-full min-w-[720px] text-left text-sm">
          <thead className="bg-muted/40 text-xs text-muted-foreground">
            <tr>
              <th className="px-3 py-2">Anchor</th>
              <th className="px-3 py-2">Close</th>
              <th className="px-3 py-2">Provenance</th>
              <th className="px-3 py-2">Rendement H{horizon}</th>
              <th className="px-3 py-2">État</th>
              <th className="px-3 py-2">Chart</th>
            </tr>
          </thead>
          <tbody>
            {result.occurrences.slice(0, 30).map((occurrence) => {
              const outcome = occurrence.horizons.find((item) => item.horizon === horizon) ?? null;
              return (
                <tr key={occurrence.occurrence_key} className="border-t">
                  <td className="px-3 py-2">{formatDate(occurrence.anchor_time)}</td>
                  <td className="px-3 py-2 tabular-nums">{occurrence.reference_close.toLocaleString("fr-FR")}</td>
                  <td className="px-3 py-2">{occurrence.candle_provenance === "synthetic_proxy" ? "Proxy" : "Native"}</td>
                  <td className="px-3 py-2 tabular-nums">{formatPct(outcome?.forward_return_pct)}</td>
                  <td className="px-3 py-2">{outcome?.complete ? "Complet" : outcome?.incomplete_reason === "end_of_series" ? "Fin de série" : "Incomplet"}</td>
                  <td className="px-3 py-2">
                    <Button type="button" size="sm" variant="outline" onClick={() => onFocusOccurrence(occurrence.anchor_time)}>
                      Voir
                    </Button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {result.occurrences.length > 30 ? (
        <p className="text-xs text-muted-foreground">30 occurrences affichées ici ; les agrégats portent sur les {result.anchor_count} anchors.</p>
      ) : null}
    </section>
  );
}

function ComparisonView({
  comparison,
  selectedHorizon,
  selectedGroup,
  onSelectHorizon,
}: {
  comparison: RunComparisonResponse;
  selectedHorizon: number | null;
  selectedGroup: { horizon: number; entries: RunComparisonHorizonEntry[] } | null;
  onSelectHorizon: (value: number) => void;
}) {
  return (
    <div className="space-y-4">
      {comparison.warnings.length > 0 ? (
        <div className="rounded-md border border-amber-500/40 bg-amber-500/10 p-3 text-sm">
          <p className="font-medium">Comparabilité à vérifier</p>
          <ul className="mt-1 list-disc space-y-1 pl-5 text-xs text-muted-foreground">
            {comparison.warnings.map((warning) => <li key={warning}>{comparisonWarningLabel(warning)}</li>)}
          </ul>
        </div>
      ) : null}

      <div className="flex flex-wrap gap-2">
        {comparison.comparable_horizons.map((horizon) => (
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

      {selectedGroup ? (
        <div className="overflow-x-auto rounded-md border">
          <table className="w-full min-w-[920px] text-left text-sm">
            <thead className="bg-muted/40 text-xs text-muted-foreground">
              <tr>
                <th className="px-3 py-2">Run</th>
                <th className="px-3 py-2">n complet</th>
                <th className="px-3 py-2">Censuré</th>
                <th className="px-3 py-2">Pos / Neg</th>
                <th className="px-3 py-2">Moyenne</th>
                <th className="px-3 py-2">Médiane</th>
                <th className="px-3 py-2">P25 / P75</th>
                <th className="px-3 py-2">Excursion haute</th>
                <th className="px-3 py-2">Excursion basse</th>
                <th className="px-3 py-2">First-hit</th>
              </tr>
            </thead>
            <tbody>
              {selectedGroup.entries.map((entry) => (
                <tr key={entry.run_key} className="border-t">
                  <td className="px-3 py-2 font-mono text-xs" title={entry.run_key}>{shortKey(entry.run_key)}</td>
                  <td className="px-3 py-2 tabular-nums">{entry.complete_occurrences}</td>
                  <td className="px-3 py-2 tabular-nums">{entry.incomplete_occurrences}</td>
                  <td className="px-3 py-2 tabular-nums">{entry.positive_returns} / {entry.negative_returns}</td>
                  <td className="px-3 py-2 tabular-nums">{formatPct(entry.mean_return_pct)}</td>
                  <td className="px-3 py-2 tabular-nums">{formatPct(entry.median_return_pct)}</td>
                  <td className="px-3 py-2 tabular-nums">{formatPct(entry.p25_return_pct)} · {formatPct(entry.p75_return_pct)}</td>
                  <td className="px-3 py-2 tabular-nums">{formatPct(entry.mean_max_upside_pct)}</td>
                  <td className="px-3 py-2 tabular-nums">{formatPct(entry.mean_max_downside_pct)}</td>
                  <td className="px-3 py-2 text-xs">{Object.entries(entry.first_hit_counts).map(([key, value]) => `${key}:${value}`).join(" · ") || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="rounded-md border border-dashed p-4 text-center text-sm text-muted-foreground">
          Aucun horizon commun à afficher.
        </div>
      )}

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {comparison.runs.map((run) => (
          <div key={run.run_key} className="rounded-md border bg-muted/10 p-3 text-xs">
            <p className="font-mono font-medium">{shortKey(run.run_key)}</p>
            <p className="mt-1 text-muted-foreground">{queryKindLabel(run.query_kind)} · n={run.anchor_count} · {provenanceLabel(run.anchor_provenance_filter)}</p>
            <p className="text-muted-foreground">{run.saved_definition_key ? `${shortKey(run.saved_definition_key)} · r${run.saved_definition_revision}` : "run libre"}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="space-y-1.5">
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
