import { appConfig } from "@/lib/config";
import type {
  AnalysisDefinition,
  AnalysisDefinitionDuplicateRequest,
  AnalysisDefinitionListResponse,
  AnalysisDefinitionPayload,
  AnalysisDefinitionRevisionListResponse,
  AnalysisDefinitionRunResponse,
  AnalysisDefinitionUpdateRequest,
  AnalysisRunListResponse,
  DefinitionStateFilter,
  QueryKind,
  RunComparisonResponse,
  StoredAnalysisRun,
} from "@/lib/context-explorer/types";

async function requestJson<T>(
  path: string,
  init?: RequestInit,
): Promise<T> {
  const response = await fetch(`${appConfig.apiBaseUrl}${path}`, {
    cache: "no-store",
    ...init,
    headers: {
      Accept: "application/json",
      ...(init?.body ? { "Content-Type": "application/json" } : {}),
      ...init?.headers,
    },
  });

  if (!response.ok) {
    const body = await response.text();
    let message = body;
    try {
      const parsed = JSON.parse(body) as { detail?: string };
      if (typeof parsed.detail === "string") message = parsed.detail;
    } catch {
      // Keep the raw response body when it is not JSON.
    }
    throw new Error(message || `Context Explorer API request failed with status ${response.status}`);
  }

  return (await response.json()) as T;
}

function queryString(values: Record<string, string | number | undefined>): string {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(values)) {
    if (value !== undefined && value !== "") params.set(key, String(value));
  }
  const query = params.toString();
  return query ? `?${query}` : "";
}

export function listDefinitions(options: {
  timeframe?: string;
  queryKind?: QueryKind;
  state?: DefinitionStateFilter;
  limit?: number;
  offset?: number;
} = {}): Promise<AnalysisDefinitionListResponse> {
  return requestJson<AnalysisDefinitionListResponse>(
    `/analysis/definitions${queryString({
      timeframe: options.timeframe,
      query_kind: options.queryKind,
      state: options.state ?? "active",
      limit: options.limit ?? 50,
      offset: options.offset ?? 0,
    })}`,
  );
}

export function getDefinition(definitionKey: string): Promise<AnalysisDefinition> {
  return requestJson<AnalysisDefinition>(`/analysis/definitions/${definitionKey}`);
}

export function createDefinition(payload: AnalysisDefinitionPayload): Promise<AnalysisDefinition> {
  return requestJson<AnalysisDefinition>("/analysis/definitions", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function reviseDefinition(
  definitionKey: string,
  payload: AnalysisDefinitionUpdateRequest,
): Promise<AnalysisDefinition> {
  return requestJson<AnalysisDefinition>(`/analysis/definitions/${definitionKey}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function listDefinitionRevisions(
  definitionKey: string,
): Promise<AnalysisDefinitionRevisionListResponse> {
  return requestJson<AnalysisDefinitionRevisionListResponse>(
    `/analysis/definitions/${definitionKey}/revisions`,
  );
}

export function duplicateDefinition(
  definitionKey: string,
  payload: AnalysisDefinitionDuplicateRequest,
): Promise<AnalysisDefinition> {
  return requestJson<AnalysisDefinition>(`/analysis/definitions/${definitionKey}/duplicate`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function archiveDefinition(
  definitionKey: string,
  archived: boolean,
): Promise<AnalysisDefinition> {
  return requestJson<AnalysisDefinition>(`/analysis/definitions/${definitionKey}/archive`, {
    method: "POST",
    body: JSON.stringify({ archived }),
  });
}

export function runDefinition(
  definitionKey: string,
  revision: number,
): Promise<AnalysisDefinitionRunResponse> {
  return requestJson<AnalysisDefinitionRunResponse>(`/analysis/definitions/${definitionKey}/run`, {
    method: "POST",
    body: JSON.stringify({ revision, persist_run: true }),
  });
}

export function listRuns(options: {
  timeframe?: string;
  queryKind?: QueryKind;
  savedDefinitionKey?: string;
  limit?: number;
  offset?: number;
} = {}): Promise<AnalysisRunListResponse> {
  return requestJson<AnalysisRunListResponse>(
    `/analysis/runs${queryString({
      timeframe: options.timeframe,
      query_kind: options.queryKind,
      saved_definition_key: options.savedDefinitionKey,
      limit: options.limit ?? 50,
      offset: options.offset ?? 0,
    })}`,
  );
}

export function getStoredRun(runKey: string): Promise<StoredAnalysisRun> {
  return requestJson<StoredAnalysisRun>(`/analysis/runs/${runKey}`);
}

export function compareRuns(runKeys: string[]): Promise<RunComparisonResponse> {
  return requestJson<RunComparisonResponse>("/analysis/compare-runs", {
    method: "POST",
    body: JSON.stringify({ run_keys: runKeys }),
  });
}
