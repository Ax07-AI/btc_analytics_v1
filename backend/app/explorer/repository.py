from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.events.registry import EVENT_REGISTRY_VERSION
from app.explorer.models import AnalysisDefinition, AnalysisDefinitionRevision
from app.indicators.registry import REGISTRY_VERSION
from app.market_data.binance import SOURCE
from app.patterns.registry import PATTERN_REGISTRY_VERSION


class AnalysisDefinitionRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(
        self,
        *,
        symbol: str,
        name: str,
        description: str | None,
        query_kind: str,
        timeframe: str,
        definition: dict[str, object],
        horizons: list[int],
        thresholds: dict[str, float | None],
        anchor_provenance_filter: str,
        parent_definition_key: str | None = None,
        parent_revision: int | None = None,
    ) -> tuple[AnalysisDefinition, AnalysisDefinitionRevision]:
        key = str(uuid4())
        now = datetime.now(UTC)
        row = AnalysisDefinition(
            definition_key=key,
            source=SOURCE,
            symbol=symbol,
            name=name,
            description=description,
            query_kind=query_kind,
            timeframe=timeframe,
            current_revision=1,
            is_archived=False,
            parent_definition_key=parent_definition_key,
            parent_revision=parent_revision,
            updated_at=now,
        )
        revision = self._revision(
            definition_key=key,
            revision=1,
            name=name,
            description=description,
            query_kind=query_kind,
            timeframe=timeframe,
            definition=definition,
            horizons=horizons,
            thresholds=thresholds,
            anchor_provenance_filter=anchor_provenance_filter,
        )
        self.session.add_all([row, revision])
        self.session.flush()
        return row, revision

    def add_revision(
        self,
        row: AnalysisDefinition,
        *,
        expected_revision: int,
        name: str,
        description: str | None,
        query_kind: str,
        timeframe: str,
        definition: dict[str, object],
        horizons: list[int],
        thresholds: dict[str, float | None],
        anchor_provenance_filter: str,
    ) -> AnalysisDefinitionRevision:
        if row.current_revision != expected_revision:
            raise ValueError(
                f"Revision conflict: expected {expected_revision}, current {row.current_revision}"
            )
        next_revision = row.current_revision + 1
        revision = self._revision(
            definition_key=row.definition_key,
            revision=next_revision,
            name=name,
            description=description,
            query_kind=query_kind,
            timeframe=timeframe,
            definition=definition,
            horizons=horizons,
            thresholds=thresholds,
            anchor_provenance_filter=anchor_provenance_filter,
        )
        row.name = name
        row.description = description
        row.query_kind = query_kind
        row.timeframe = timeframe
        row.current_revision = next_revision
        row.updated_at = datetime.now(UTC)
        self.session.add(revision)
        self.session.flush()
        return revision

    def get(self, definition_key: str) -> AnalysisDefinition | None:
        return self.session.scalar(
            select(AnalysisDefinition).where(
                AnalysisDefinition.definition_key == definition_key
            )
        )

    def get_revision(
        self, definition_key: str, revision: int
    ) -> AnalysisDefinitionRevision | None:
        return self.session.scalar(
            select(AnalysisDefinitionRevision).where(
                AnalysisDefinitionRevision.definition_key == definition_key,
                AnalysisDefinitionRevision.revision == revision,
            )
        )

    def list_revisions(self, definition_key: str) -> list[AnalysisDefinitionRevision]:
        return list(
            self.session.scalars(
                select(AnalysisDefinitionRevision)
                .where(AnalysisDefinitionRevision.definition_key == definition_key)
                .order_by(AnalysisDefinitionRevision.revision.desc())
            )
        )

    def list_definitions(
        self,
        *,
        symbol: str,
        timeframe: str | None,
        query_kind: str | None,
        archived: bool | None,
        limit: int,
        offset: int,
    ) -> tuple[int, list[AnalysisDefinition]]:
        conditions = [AnalysisDefinition.symbol == symbol]
        if timeframe is not None:
            conditions.append(AnalysisDefinition.timeframe == timeframe)
        if query_kind is not None:
            conditions.append(AnalysisDefinition.query_kind == query_kind)
        if archived is not None:
            conditions.append(AnalysisDefinition.is_archived.is_(archived))
        total = self.session.scalar(
            select(func.count()).select_from(AnalysisDefinition).where(*conditions)
        )
        rows = list(
            self.session.scalars(
                select(AnalysisDefinition)
                .where(*conditions)
                .order_by(AnalysisDefinition.updated_at.desc())
                .limit(limit)
                .offset(offset)
            )
        )
        return int(total or 0), rows

    def set_archived(self, row: AnalysisDefinition, archived: bool) -> None:
        row.is_archived = archived
        row.updated_at = datetime.now(UTC)
        self.session.flush()

    def _revision(
        self,
        *,
        definition_key: str,
        revision: int,
        name: str,
        description: str | None,
        query_kind: str,
        timeframe: str,
        definition: dict[str, object],
        horizons: list[int],
        thresholds: dict[str, float | None],
        anchor_provenance_filter: str,
    ) -> AnalysisDefinitionRevision:
        return AnalysisDefinitionRevision(
            definition_key=definition_key,
            revision=revision,
            name=name,
            description=description,
            query_kind=query_kind,
            timeframe=timeframe,
            definition=definition,
            horizons=horizons,
            thresholds=thresholds,
            anchor_provenance_filter=anchor_provenance_filter,
            indicator_registry_version=REGISTRY_VERSION,
            event_registry_version=EVENT_REGISTRY_VERSION,
            pattern_registry_version=PATTERN_REGISTRY_VERSION,
        )
