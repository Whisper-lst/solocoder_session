from fastapi import APIRouter, HTTPException
from typing import List, Dict, Optional
from datetime import datetime
import json
import os
import uuid

from app.models.dashboard import (
    Dashboard,
    DashboardCreate,
    DashboardUpdate
)

router = APIRouter(prefix="/dashboards", tags=["dashboards"])

DASHBOARDS_FILE = "dashboards.json"


def _load_dashboards() -> Dict[str, Dashboard]:
    dashboards: Dict[str, Dashboard] = {}
    if os.path.exists(DASHBOARDS_FILE):
        try:
            with open(DASHBOARDS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                for item in data.get("dashboards", []):
                    dash = Dashboard(**item)
                    dashboards[dash.id] = dash
        except Exception:
            pass
    return dashboards


def _save_dashboards(dashboards: Dict[str, Dashboard]):
    data = {
        "dashboards": [
            {
                **dash.model_dump(),
                "created_at": dash.created_at.isoformat() if dash.created_at else None,
                "updated_at": dash.updated_at.isoformat() if dash.updated_at else None
            }
            for dash in dashboards.values()
        ]
    }
    with open(DASHBOARDS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)


@router.get("/", response_model=List[Dashboard])
async def list_dashboards():
    dashboards = _load_dashboards()
    return list(dashboards.values())


@router.get("/{dashboard_id}", response_model=Dashboard)
async def get_dashboard(dashboard_id: str):
    dashboards = _load_dashboards()
    if dashboard_id not in dashboards:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    return dashboards[dashboard_id]


@router.post("/", response_model=Dashboard)
async def create_dashboard(dash_create: DashboardCreate):
    now = datetime.now()
    dash_id = f"dash_{int(now.timestamp())}"
    
    dashboard = Dashboard(
        id=dash_id,
        uid=str(uuid.uuid4()),
        title=dash_create.title,
        description=dash_create.description,
        tags=dash_create.tags,
        panels=dash_create.panels,
        created_at=now,
        updated_at=now,
        version=1
    )
    
    dashboards = _load_dashboards()
    dashboards[dashboard.id] = dashboard
    _save_dashboards(dashboards)
    
    return dashboard


@router.put("/{dashboard_id}", response_model=Dashboard)
async def update_dashboard(dashboard_id: str, dash_update: DashboardUpdate):
    dashboards = _load_dashboards()
    
    if dashboard_id not in dashboards:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    
    dashboard = dashboards[dashboard_id]
    
    if dash_update.title is not None:
        dashboard.title = dash_update.title
    if dash_update.description is not None:
        dashboard.description = dash_update.description
    if dash_update.tags is not None:
        dashboard.tags = dash_update.tags
    if dash_update.panels is not None:
        dashboard.panels = dash_update.panels
    
    dashboard.updated_at = datetime.now()
    dashboard.version += 1
    
    dashboards[dashboard_id] = dashboard
    _save_dashboards(dashboards)
    
    return dashboard


@router.delete("/{dashboard_id}")
async def delete_dashboard(dashboard_id: str):
    dashboards = _load_dashboards()
    
    if dashboard_id not in dashboards:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    
    del dashboards[dashboard_id]
    _save_dashboards(dashboards)
    
    return {"message": "Dashboard deleted"}
