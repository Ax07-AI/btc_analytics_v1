from typing import cast

from sqlalchemy.orm import Session

from app.contexts.schemas import ContextResolveRequest
from app.explorer.models import AnalysisDefinition, AnalysisDefinitionRevision
from app.explorer.repository import AnalysisDefinitionRepository
from app.explorer.schemas import (
    AnalysisDefinitionDuplicateRequest,
    AnalysisDefinitionPayload,
    AnalysisDefinitionUpdateRequest,
    AnchorProvenanceFilter,
    RunComparisonHorizon,
    RunComparisonHorizonEntry,
    RunComparisonResponse,
    RunComparisonRun,
)
from app.forward_analysis.models import AnalysisRun
from app.forward_analysis.repository import AnalysisRunRepository
from app.forward_analysis.schemas import ForwardAnalysisRequest
from app.market_data.timeframes import validate_timeframe
from app.sequences.schemas import SequenceResolveRequest


class AnalysisDefinitionService:
    def __init__(self, session: Session, *, symbol: str) -> None:
        self.session = session
        self.symbol = symbol
        self.repository = AnalysisDefinitionRepository(session)

    def create(
        self, payload: AnalysisDefinitionPayload
    ) -> tuple[AnalysisDefinition, AnalysisDefinitionRevision]:
        query_kind, definition = _serialize_definition(payload)
        validate_timeframe(payload.timeframe)
        row, revision = self.repository.create(
            symbol=self.symbol,
            name=payload.name,
            description=payload.description,
            query_kind=query_kind,
            timeframe=payload.timeframe,
            definition=definition,
            horizons=_validated_horizons(payload.horizons),
            thresholds=_thresholds(payload),
            anchor_provenance_filter=payload.anchor_provenance_filter,
        )
        self.session.commit()
        return row, revision

    def update(
        self,
        row: AnalysisDefinition,
        payload: AnalysisDefinitionUpdateRequest,
    ) -> AnalysisDefinitionRevision:
        if row.is_archived:
            raise ValueError("Archived definitions cannot be revised")
        query_kind, definition = _serialize_definition(payload)
        validate_timeframe(payload.timeframe)
        revision = self.repository.add_revision(
            row,
            expected_revision=payload.expected_revision,
            name=payload.name,
            description=payload.description,
            query_kind=query_kind,
            timeframe=payload.timeframe,
            definition=definition,
            horizons=_validated_horizons(payload.horizons),
            thresholds=_thresholds(payload),
            anchor_provenance_filter=payload.anchor_provenance_filter,
        )
        self.session.commit()
        return revision

    def duplicate(
        self,
        row: AnalysisDefinition,
        payload: AnalysisDefinitionDuplicateRequest,
    ) -> tuple[AnalysisDefinition, AnalysisDefinitionRevision]:
        source_revision = payload.revision or row.current_revision
        revision = self.repository.get_revision(row.definition_key, source_revision)
        if revision is None:
            raise ValueError("Definition revision not found")
        duplicate, duplicate_revision = self.repository.create(
            symbol=self.symbol,
            name=payload.name or f"{revision.name} (copy)",
            description=(
                payload.description if payload.description is not None else revision.description
            ),
            query_kind=revision.query_kind,
            timeframe=revision.timeframe,
            definition=revision.definition,
            horizons=revision.horizons,
            thresholds=revision.thresholds,
            anchor_provenance_filter=revision.anchor_provenance_filter,
            parent_definition_key=row.definition_key,
            parent_revision=source_revision,
        )
        self.session.commit()
        return duplicate, duplicate_revision

    def forward_request(
        self,
        revision: AnalysisDefinitionRevision,
        *,
        persist_run: bool,
    ) -> ForwardAnalysisRequest:
        context: ContextResolveRequest | None = None
        sequence: SequenceResolveRequest | None = None
        if revision.query_kind == "context":
            context = ContextResolveRequest.model_validate(revision.definition)
        elif revision.query_kind == "sequence":
            sequence = SequenceResolveRequest.model_validate(revision.definition)
        else:
            raise ValueError(f"Unsupported saved query kind: {revision.query_kind}")
        return ForwardAnalysisRequest(
            timeframe=revision.timeframe,
            context=context,
            sequence=sequence,
            horizons=revision.horizons,
            first_hit_up_pct=revision.thresholds.get("first_hit_up_pct"),
            first_hit_down_pct=revision.thresholds.get("first_hit_down_pct"),
            persist_run=persist_run,
            anchor_provenance_filter=cast(
                AnchorProvenanceFilter, revision.anchor_provenance_filter
            ),
        )


class RunComparisonService:
    def __init__(self, session: Session) -> None:
        self.repository = AnalysisRunRepository(session)

    def compare(self, run_keys: list[str]) -> RunComparisonResponse:
        if len(run_keys) < 2:
            raise ValueError("At least two run_keys are required")
        if len(set(run_keys)) != len(run_keys):
            raise ValueError("run_keys must be unique")
        rows: list[AnalysisRun] = []
        for run_key in run_keys:
            row = self.repository.get(run_key)
            if row is None:
                raise ValueError(f"Analysis run not found: {run_key}")
            rows.append(row)

        common_horizons = set(rows[0].horizons)
        for row in rows[1:]:
            common_horizons.intersection_update(row.horizons)
        comparable_horizons = sorted(common_horizons)
        warnings = _comparison_warnings(rows)
        horizon_groups: list[RunComparisonHorizon] = []
        for horizon in comparable_horizons:
            entries: list[RunComparisonHorizonEntry] = []
            for row in rows:
                stats = _stats_for_horizon(row.summary, horizon)
                entries.append(
                    RunComparisonHorizonEntry(
                        run_key=row.run_key,
                        complete_occurrences=_int(stats, "complete_occurrences"),
                        incomplete_occurrences=_int(stats, "incomplete_occurrences"),
                        positive_returns=_int(stats, "positive_returns"),
                        negative_returns=_int(stats, "negative_returns"),
                        mean_return_pct=_float_or_none(stats, "mean_return_pct"),
                        median_return_pct=_float_or_none(stats, "median_return_pct"),
                        p25_return_pct=_float_or_none(stats, "p25_return_pct"),
                        p75_return_pct=_float_or_none(stats, "p75_return_pct"),
                        mean_max_upside_pct=_float_or_none(stats, "mean_max_upside_pct"),
                        mean_max_downside_pct=_float_or_none(stats, "mean_max_downside_pct"),
                        first_hit_counts=_string_int_dict(stats.get("first_hit_counts")),
                    )
                )
            horizon_groups.append(RunComparisonHorizon(horizon=horizon, entries=entries))

        return RunComparisonResponse(
            comparable_horizons=comparable_horizons,
            warnings=warnings,
            runs=[
                RunComparisonRun(
                    run_key=row.run_key,
                    timeframe=row.timeframe,
                    query_kind=row.query_kind,
                    engine_version=row.engine_version,
                    indicator_registry_version=row.indicator_registry_version,
                    event_registry_version=row.event_registry_version,
                    pattern_registry_version=row.pattern_registry_version,
                    anchor_provenance_filter=row.anchor_provenance_filter,
                    saved_definition_key=row.saved_definition_key,
                    saved_definition_revision=row.saved_definition_revision,
                    anchor_count=row.anchor_count,
                    horizons=row.horizons,
                    created_at=row.created_at,
                )
                for row in rows
            ],
            horizons=horizon_groups,
        )


def _serialize_definition(
    payload: AnalysisDefinitionPayload,
) -> tuple[str, dict[str, object]]:
    if payload.context is not None:
        return (
            "context",
            cast(dict[str, object], payload.context.model_dump(mode="json", by_alias=True)),
        )
    assert payload.sequence is not None
    return (
        "sequence",
        cast(dict[str, object], payload.sequence.model_dump(mode="json", by_alias=True)),
    )


def _validated_horizons(horizons: list[int]) -> list[int]:
    if any(value < 1 or value > 2_000 for value in horizons):
        raise ValueError("Horizons must be between 1 and 2000 candles")
    return sorted(set(horizons))


def _thresholds(payload: AnalysisDefinitionPayload) -> dict[str, float | None]:
    return {
        "first_hit_up_pct": payload.first_hit_up_pct,
        "first_hit_down_pct": payload.first_hit_down_pct,
    }


def _comparison_warnings(rows: list[AnalysisRun]) -> list[str]:
    typed_rows = rows
    warnings: list[str] = []
    fields = (
        ("timeframe", "timeframes differ"),
        ("query_kind", "query kinds differ"),
        ("engine_version", "forward engine versions differ"),
        ("indicator_registry_version", "indicator registry versions differ"),
        ("event_registry_version", "event registry versions differ"),
        ("pattern_registry_version", "pattern registry versions differ"),
        ("anchor_provenance_filter", "anchor provenance filters differ"),
    )
    for field, message in fields:
        if len({getattr(row, field) for row in typed_rows}) > 1:
            warnings.append(message)
    common_horizons = set(typed_rows[0].horizons)
    for row in typed_rows[1:]:
        common_horizons.intersection_update(row.horizons)
    if not common_horizons:
        warnings.append("runs have no common horizons")
    return warnings


def _stats_for_horizon(summary: dict[str, object], horizon: int) -> dict[str, object]:
    raw = summary.get("statistics")
    if not isinstance(raw, list):
        raise ValueError("Stored run summary has no statistics list")
    for item in raw:
        if isinstance(item, dict) and item.get("horizon") == horizon:
            return cast(dict[str, object], item)
    raise ValueError(f"Stored run summary missing horizon {horizon}")


def _int(values: dict[str, object], key: str) -> int:
    value = values.get(key)
    if not isinstance(value, int):
        raise ValueError(f"Stored run statistic {key} is invalid")
    return value


def _float_or_none(values: dict[str, object], key: str) -> float | None:
    value = values.get(key)
    if value is None:
        return None
    if isinstance(value, int | float):
        return float(value)
    raise ValueError(f"Stored run statistic {key} is invalid")


def _string_int_dict(value: object) -> dict[str, int]:
    if not isinstance(value, dict):
        raise ValueError("Stored first_hit_counts is invalid")
    result: dict[str, int] = {}
    for key, count in value.items():
        if not isinstance(key, str) or not isinstance(count, int):
            raise ValueError("Stored first_hit_counts is invalid")
        result[key] = count
    return result
