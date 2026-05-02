from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    data_pipeline,
    data_warehouse,
    feature_flags,
    product_analytics,
    projects,
    session_replay,
    surveys,
    users,
    web_analytics,
)

router = APIRouter()

router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
router.include_router(users.router, prefix="/users", tags=["Users"])
router.include_router(projects.router, prefix="/projects", tags=["Projects"])
router.include_router(
    product_analytics.router, prefix="/product-analytics", tags=["Product Analytics"]
)
router.include_router(web_analytics.router, prefix="/web-analytics", tags=["Web Analytics"])
router.include_router(feature_flags.router, prefix="/feature-flags", tags=["Feature Flags"])
router.include_router(session_replay.router, prefix="/session-replay", tags=["Session Replay"])
router.include_router(surveys.router, prefix="/surveys", tags=["Surveys"])
router.include_router(data_pipeline.router, prefix="/data-pipeline", tags=["Data Pipeline"])
router.include_router(data_warehouse.router, prefix="/data-warehouse", tags=["Data Warehouse"])
