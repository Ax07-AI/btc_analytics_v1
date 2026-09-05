from fastapi import APIRouter

from app.api.routes.analysis import router as analysis_router
from app.api.routes.context_explorer import router as context_explorer_router
from app.api.routes.forward_analysis import router as forward_analysis_router
from app.api.routes.health import router as health_router
from app.api.routes.market import router as market_router
from app.api.routes.pattern_calibration import router as pattern_calibration_router
from app.api.routes.patterns import router as patterns_router
from app.api.routes.zigzag import router as zigzag_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(analysis_router)
api_router.include_router(context_explorer_router)
api_router.include_router(forward_analysis_router)
api_router.include_router(health_router)
api_router.include_router(market_router)
api_router.include_router(patterns_router)
api_router.include_router(pattern_calibration_router)
api_router.include_router(zigzag_router)
