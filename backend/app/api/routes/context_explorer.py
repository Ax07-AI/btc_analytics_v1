from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.routes.forward_analysis import build_forward_response
from app.core.config import Settings, get_settings
from app.db.session import get_db_session
from app.explorer.models import AnalysisDefinition, AnalysisDefinitionRevision
from app.explorer.repository import AnalysisDefinitionRepository
from app.explorer.schemas import (
    AnalysisDefinitionArchiveRequest,
    AnalysisDefinitionDuplicateRequest,
    AnalysisDefinitionListItemResponse,
    AnalysisDefinitionListResponse,
    AnalysisDefinitionPayload,
    AnalysisDefinitionResponse,
    AnalysisDefinitionRevisionListResponse,
    AnalysisDefinitionRevisionResponse,
    AnalysisDefinitionRunRequest,
    AnalysisDefinitionRunResponse,
    AnalysisDefinitionUpdateRequest,
    AnalysisRunListItemResponse,
    AnalysisRunListResponse,
    RunComparisonRequest,
    RunComparisonResponse,
)
from app.explorer.service import AnalysisDefinitionService, RunComparisonService
from app.forward_analysis.repository import AnalysisRunRepository
from app.forward_analysis.service import ForwardAnalysisService

router = APIRouter(prefix="/analysis", tags=["context-explorer"])


@router.post("/definitions", response_model=AnalysisDefinitionResponse, status_code=201)
def create_definition(
    payload: AnalysisDefinitionPayload,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AnalysisDefinitionResponse:
    service = AnalysisDefinitionService(session, symbol=settings.symbol)
    try:
        row, revision = service.create(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _definition_response(row, revision)


@router.get("/definitions", response_model=AnalysisDefinitionListResponse)
def list_definitions(
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    timeframe: Annotated[str | None, Query()] = None,
    query_kind: Annotated[Literal["context", "sequence"] | None, Query()] = None,
    state: Annotated[Literal["active", "archived", "all"], Query()] = "active",
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AnalysisDefinitionListResponse:
    archived = None if state == "all" else state == "archived"
    total, rows = AnalysisDefinitionRepository(session).list_definitions(
        symbol=settings.symbol,
        timeframe=timeframe,
        query_kind=query_kind,
        archived=archived,
        limit=limit,
        offset=offset,
    )
    return AnalysisDefinitionListResponse(
        total=total,
        items=[_definition_list_item(row) for row in rows],
    )


@router.get("/definitions/{definition_key}", response_model=AnalysisDefinitionResponse)
def get_definition(
    definition_key: str,
    session: Annotated[Session, Depends(get_db_session)],
) -> AnalysisDefinitionResponse:
    repository = AnalysisDefinitionRepository(session)
    row = _get_definition_or_404(repository, definition_key)
    revision = repository.get_revision(definition_key, row.current_revision)
    if revision is None:
        raise HTTPException(status_code=500, detail="Current definition revision is missing")
    return _definition_response(row, revision)


@router.put("/definitions/{definition_key}", response_model=AnalysisDefinitionResponse)
def revise_definition(
    definition_key: str,
    payload: AnalysisDefinitionUpdateRequest,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AnalysisDefinitionResponse:
    repository = AnalysisDefinitionRepository(session)
    row = _get_definition_or_404(repository, definition_key)
    service = AnalysisDefinitionService(session, symbol=settings.symbol)
    try:
        revision = service.update(row, payload)
    except ValueError as exc:
        status_code = 409 if str(exc).startswith("Revision conflict") else 422
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return _definition_response(row, revision)


@router.get(
    "/definitions/{definition_key}/revisions",
    response_model=AnalysisDefinitionRevisionListResponse,
)
def list_definition_revisions(
    definition_key: str,
    session: Annotated[Session, Depends(get_db_session)],
) -> AnalysisDefinitionRevisionListResponse:
    repository = AnalysisDefinitionRepository(session)
    row = _get_definition_or_404(repository, definition_key)
    revisions = repository.list_revisions(definition_key)
    return AnalysisDefinitionRevisionListResponse(
        definition_key=definition_key,
        current_revision=row.current_revision,
        revisions=[_revision_response(item) for item in revisions],
    )


@router.post(
    "/definitions/{definition_key}/duplicate",
    response_model=AnalysisDefinitionResponse,
    status_code=201,
)
def duplicate_definition(
    definition_key: str,
    payload: AnalysisDefinitionDuplicateRequest,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AnalysisDefinitionResponse:
    repository = AnalysisDefinitionRepository(session)
    row = _get_definition_or_404(repository, definition_key)
    service = AnalysisDefinitionService(session, symbol=settings.symbol)
    try:
        duplicate, revision = service.duplicate(row, payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _definition_response(duplicate, revision)


@router.post(
    "/definitions/{definition_key}/archive",
    response_model=AnalysisDefinitionResponse,
)
def archive_definition(
    definition_key: str,
    payload: AnalysisDefinitionArchiveRequest,
    session: Annotated[Session, Depends(get_db_session)],
) -> AnalysisDefinitionResponse:
    repository = AnalysisDefinitionRepository(session)
    row = _get_definition_or_404(repository, definition_key)
    repository.set_archived(row, payload.archived)
    session.commit()
    revision = repository.get_revision(definition_key, row.current_revision)
    if revision is None:
        raise HTTPException(status_code=500, detail="Current definition revision is missing")
    return _definition_response(row, revision)


@router.post(
    "/definitions/{definition_key}/run",
    response_model=AnalysisDefinitionRunResponse,
)
def run_definition(
    definition_key: str,
    payload: AnalysisDefinitionRunRequest,
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AnalysisDefinitionRunResponse:
    repository = AnalysisDefinitionRepository(session)
    row = _get_definition_or_404(repository, definition_key)
    revision_number = payload.revision or row.current_revision
    revision = repository.get_revision(definition_key, revision_number)
    if revision is None:
        raise HTTPException(status_code=404, detail="Definition revision not found")
    service = AnalysisDefinitionService(session, symbol=settings.symbol)
    try:
        request = service.forward_request(revision, persist_run=payload.persist_run)
        run_key, query_kind, anchors, outcomes, statistics = ForwardAnalysisService(
            session, symbol=settings.symbol
        ).run(
            request,
            saved_definition_key=definition_key,
            saved_definition_revision=revision_number,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    result = build_forward_response(
        payload=request,
        symbol=settings.symbol,
        run_key=run_key,
        query_kind=query_kind,
        anchor_count=len(anchors),
        outcomes=outcomes,
        statistics=statistics,
    )
    return AnalysisDefinitionRunResponse(
        definition_key=definition_key,
        revision=revision_number,
        result=result,
    )


@router.get("/runs", response_model=AnalysisRunListResponse)
def list_runs(
    session: Annotated[Session, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    timeframe: Annotated[str | None, Query()] = None,
    query_kind: Annotated[str | None, Query()] = None,
    saved_definition_key: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AnalysisRunListResponse:
    total, rows = AnalysisRunRepository(session).list(
        symbol=settings.symbol,
        timeframe=timeframe,
        query_kind=query_kind,
        saved_definition_key=saved_definition_key,
        limit=limit,
        offset=offset,
    )
    return AnalysisRunListResponse(
        total=total,
        items=[
            AnalysisRunListItemResponse(
                run_key=row.run_key,
                timeframe=row.timeframe,
                query_kind=row.query_kind,
                engine_version=row.engine_version,
                anchor_provenance_filter=row.anchor_provenance_filter,
                saved_definition_key=row.saved_definition_key,
                saved_definition_revision=row.saved_definition_revision,
                anchor_count=row.anchor_count,
                horizons=row.horizons,
                created_at=row.created_at,
            )
            for row in rows
        ],
    )


@router.post("/compare-runs", response_model=RunComparisonResponse)
def compare_runs(
    payload: RunComparisonRequest,
    session: Annotated[Session, Depends(get_db_session)],
) -> RunComparisonResponse:
    try:
        return RunComparisonService(session).compare(payload.run_keys)
    except ValueError as exc:
        message = str(exc)
        status_code = 404 if message.startswith("Analysis run not found") else 422
        raise HTTPException(status_code=status_code, detail=message) from exc


def _get_definition_or_404(
    repository: AnalysisDefinitionRepository,
    definition_key: str,
) -> AnalysisDefinition:
    row = repository.get(definition_key)
    if row is None:
        raise HTTPException(status_code=404, detail="Analysis definition not found")
    return row


def _definition_response(
    row: AnalysisDefinition,
    revision: AnalysisDefinitionRevision,
) -> AnalysisDefinitionResponse:
    return AnalysisDefinitionResponse(
        definition_key=row.definition_key,
        source=row.source,
        symbol=row.symbol,
        name=row.name,
        description=row.description,
        query_kind=row.query_kind,
        timeframe=row.timeframe,
        current_revision=row.current_revision,
        is_archived=row.is_archived,
        parent_definition_key=row.parent_definition_key,
        parent_revision=row.parent_revision,
        created_at=row.created_at,
        updated_at=row.updated_at,
        revision=_revision_response(revision),
    )


def _definition_list_item(row: AnalysisDefinition) -> AnalysisDefinitionListItemResponse:
    return AnalysisDefinitionListItemResponse(
        definition_key=row.definition_key,
        name=row.name,
        description=row.description,
        query_kind=row.query_kind,
        timeframe=row.timeframe,
        current_revision=row.current_revision,
        is_archived=row.is_archived,
        parent_definition_key=row.parent_definition_key,
        parent_revision=row.parent_revision,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _revision_response(
    revision: AnalysisDefinitionRevision,
) -> AnalysisDefinitionRevisionResponse:
    return AnalysisDefinitionRevisionResponse(
        definition_key=revision.definition_key,
        revision=revision.revision,
        name=revision.name,
        description=revision.description,
        query_kind=revision.query_kind,
        timeframe=revision.timeframe,
        definition=revision.definition,
        horizons=revision.horizons,
        thresholds=revision.thresholds,
        anchor_provenance_filter=revision.anchor_provenance_filter,
        indicator_registry_version=revision.indicator_registry_version,
        event_registry_version=revision.event_registry_version,
        pattern_registry_version=revision.pattern_registry_version,
        created_at=revision.created_at,
    )
