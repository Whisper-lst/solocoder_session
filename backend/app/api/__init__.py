from fastapi import APIRouter
from app.api.datasources import router as datasources_router
from app.api.dashboards import router as dashboards_router

api_router = APIRouter()

api_router.include_router(datasources_router)
api_router.include_router(dashboards_router)
