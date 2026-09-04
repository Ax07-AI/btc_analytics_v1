from typing import Literal, TypedDict

from fastapi import APIRouter, HTTPException, status

from app.core.config import get_settings
from app.db.session import check_database

router = APIRouter(prefix="/health", tags=["health"])


class LiveResponse(TypedDict):
    status: Literal["ok"]
    service: str
    symbol: str


class ReadyResponse(TypedDict):
    status: Literal["ready"]
    database: Literal["ok"]


@router.get("/live")
def liveness() -> LiveResponse:
    settings = get_settings()
    return {"status": "ok", "service": "btc-analytics-api", "symbol": settings.symbol}


@router.get("/ready")
def readiness() -> ReadyResponse:
    try:
        check_database()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="database_not_ready",
        ) from exc
    return {"status": "ready", "database": "ok"}
