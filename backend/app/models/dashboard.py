from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum


class PanelType(str, Enum):
    TIMESERIES = "timeseries"
    STAT = "stat"
    GAUGE = "gauge"
    TABLE = "table"
    PIECHART = "piechart"
    BARCHART = "barchart"


class PanelPosition(BaseModel):
    x: int = 0
    y: int = 0
    w: int = 12
    h: int = 8


class PanelTarget(BaseModel):
    ref_id: str
    datasource_id: Optional[str] = None
    query: str
    format: str = "time_series"


class Panel(BaseModel):
    id: str
    title: str
    type: PanelType
    position: PanelPosition
    targets: List[PanelTarget] = Field(default_factory=list)
    options: Dict[str, Any] = Field(default_factory=dict)
    field_config: Dict[str, Any] = Field(default_factory=dict)


class Dashboard(BaseModel):
    id: Optional[str] = None
    uid: Optional[str] = None
    title: str
    description: str = ""
    tags: List[str] = Field(default_factory=list)
    timezone: str = "browser"
    panels: List[Panel] = Field(default_factory=list)
    template_variables: Dict[str, Any] = Field(default_factory=dict)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    version: int = 1


class DashboardCreate(BaseModel):
    title: str
    description: str = ""
    tags: List[str] = Field(default_factory=list)
    panels: List[Panel] = Field(default_factory=list)


class DashboardUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    panels: Optional[List[Panel]] = None
