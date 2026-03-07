from pydantic import BaseModel
from typing import List, Optional
from datetime import date, datetime

class ProjectConfig(BaseModel):
    project_id: str
    project_name: str
    xm_code: str
    installed_power_kw: float
    loss_pct_allowed: float
    has_main_meter: bool
    has_backup_meter: bool
    has_consumption_meter: bool

class HourlySeries(BaseModel):
    project_id: str
    date: date
    source: str # quoia_main|quoia_backup|fusion_inverters|manual
    metric: str # generation|consumption
    unit: str # kWh
    values: List[float] # 24 numbers
    total: float
    missing_hours: List[int]
    quality_flags: List[str]

class ValidationResult(BaseModel):
    project_id: str
    date: date
    status: str # AUTO_OK|AUTO_RECOVERED|REQUIERE_REVISION_HUMANA|MANUAL_REQUIRED|ALERT
    source_used: str
    inverters_total: float
    meter_total: float
    deviation_pct: float
    allowed_loss_pct: float
    reason: str
    actions_taken: List[str]
    xm_ready: bool
    human_approval_required: bool

class ReviewDecision(BaseModel):
    project_id: str
    date: date
    suggested_source: str
    approved_source: str
    decision: str
    reviewed_by: str
    notes: Optional[str] = None
    reviewed_at: datetime

class ApproveSourceRequest(BaseModel):
    date: date
    approved_source: str
    reviewed_by: str
    notes: Optional[str] = None

class MarkManualRequest(BaseModel):
    date: date
    reviewed_by: str
    notes: Optional[str] = None
