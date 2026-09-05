import type {
  ContextResolveRequest,
  ForwardAnalysisResponse,
  SequenceResolveRequest,
} from "@/lib/forward-analysis/types";

export type QueryKind = "context" | "sequence";
export type AnchorProvenanceFilter = "all" | "native_only" | "synthetic_only";
export type DefinitionStateFilter = "active" | "archived" | "all";

export type AnalysisDefinitionPayload = {
  name: string;
  description?: string | null;
  timeframe: string;
  context?: ContextResolveRequest;
  sequence?: SequenceResolveRequest;
  horizons: number[];
  first_hit_up_pct?: number;
  first_hit_down_pct?: number;
  anchor_provenance_filter: AnchorProvenanceFilter;
};

export type AnalysisDefinitionUpdateRequest = AnalysisDefinitionPayload & {
  expected_revision: number;
};

export type AnalysisDefinitionDuplicateRequest = {
  name?: string;
  description?: string | null;
  revision?: number;
};

export type AnalysisDefinitionRevision = {
  definition_key: string;
  revision: number;
  name: string;
  description: string | null;
  query_kind: QueryKind;
  timeframe: string;
  definition: ContextResolveRequest | SequenceResolveRequest;
  horizons: number[];
  thresholds: {
    first_hit_up_pct: number | null;
    first_hit_down_pct: number | null;
  };
  anchor_provenance_filter: AnchorProvenanceFilter;
  indicator_registry_version: string;
  event_registry_version: string;
  pattern_registry_version: string;
  created_at: string;
};

export type AnalysisDefinition = {
  definition_key: string;
  source: string;
  symbol: string;
  name: string;
  description: string | null;
  query_kind: QueryKind;
  timeframe: string;
  current_revision: number;
  is_archived: boolean;
  parent_definition_key: string | null;
  parent_revision: number | null;
  created_at: string;
  updated_at: string;
  revision: AnalysisDefinitionRevision;
};

export type AnalysisDefinitionListItem = {
  definition_key: string;
  name: string;
  description: string | null;
  query_kind: QueryKind;
  timeframe: string;
  current_revision: number;
  is_archived: boolean;
  parent_definition_key: string | null;
  parent_revision: number | null;
  created_at: string;
  updated_at: string;
};

export type AnalysisDefinitionListResponse = {
  total: number;
  items: AnalysisDefinitionListItem[];
};

export type AnalysisDefinitionRevisionListResponse = {
  definition_key: string;
  current_revision: number;
  revisions: AnalysisDefinitionRevision[];
};

export type AnalysisDefinitionRunResponse = {
  definition_key: string;
  revision: number;
  result: ForwardAnalysisResponse;
};

export type AnalysisRunListItem = {
  run_key: string;
  timeframe: string;
  query_kind: string;
  engine_version: string;
  anchor_provenance_filter: AnchorProvenanceFilter;
  saved_definition_key: string | null;
  saved_definition_revision: number | null;
  anchor_count: number;
  horizons: number[];
  created_at: string;
};

export type AnalysisRunListResponse = {
  total: number;
  items: AnalysisRunListItem[];
};

export type StoredAnalysisRun = {
  run_key: string;
  source: string;
  symbol: string;
  timeframe: string;
  engine_version: string;
  query_kind: string;
  definition: ContextResolveRequest | SequenceResolveRequest;
  horizons: number[];
  thresholds: {
    first_hit_up_pct: number | null;
    first_hit_down_pct: number | null;
  };
  indicator_registry_version: string;
  event_registry_version: string;
  pattern_registry_version: string;
  anchor_provenance_filter: AnchorProvenanceFilter;
  saved_definition_key: string | null;
  saved_definition_revision: number | null;
  anchor_count: number;
  summary: {
    statistics?: unknown[];
    [key: string]: unknown;
  };
  created_at: string;
};

export type RunComparisonHorizonEntry = {
  run_key: string;
  complete_occurrences: number;
  incomplete_occurrences: number;
  positive_returns: number;
  negative_returns: number;
  mean_return_pct: number | null;
  median_return_pct: number | null;
  p25_return_pct: number | null;
  p75_return_pct: number | null;
  mean_max_upside_pct: number | null;
  mean_max_downside_pct: number | null;
  first_hit_counts: Record<string, number>;
};

export type RunComparisonHorizon = {
  horizon: number;
  entries: RunComparisonHorizonEntry[];
};

export type RunComparisonRun = {
  run_key: string;
  timeframe: string;
  query_kind: string;
  engine_version: string;
  indicator_registry_version: string;
  event_registry_version: string;
  pattern_registry_version: string;
  anchor_provenance_filter: AnchorProvenanceFilter;
  saved_definition_key: string | null;
  saved_definition_revision: number | null;
  anchor_count: number;
  horizons: number[];
  created_at: string;
};

export type RunComparisonResponse = {
  comparable_horizons: number[];
  warnings: string[];
  runs: RunComparisonRun[];
  horizons: RunComparisonHorizon[];
};
