from sqlalchemy import Column, String, Float, Boolean, Integer, Date, DateTime, JSON
from app.db import Base

class Project(Base):
    __tablename__ = "projects"
    project_id = Column(String, primary_key=True, index=True)
    project_name = Column(String, nullable=False)
    xm_code = Column(String, nullable=False)
    installed_power_kw = Column(Float, nullable=False)
    loss_pct_allowed = Column(Float, nullable=False)
    has_main_meter = Column(Boolean, default=False)
    has_backup_meter = Column(Boolean, default=False)
    has_consumption_meter = Column(Boolean, default=False)

class HourlyData(Base):
    __tablename__ = "hourly_data"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(String, index=True)
    date = Column(Date, index=True)
    source = Column(String)
    metric = Column(String)
    unit = Column(String)
    values = Column(JSON) # 24 values list
    total = Column(Float)
    missing_hours = Column(JSON)
    quality_flags = Column(JSON)

class Validation(Base):
    __tablename__ = "validations"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(String, index=True)
    date = Column(Date, index=True)
    status = Column(String)
    source_used = Column(String)
    deviation_pct = Column(Float)
    reason = Column(String)
    json_snapshot = Column(JSON)

class ReviewDecision(Base):
    __tablename__ = "review_decisions"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(String, index=True)
    date = Column(Date, index=True)
    suggested_source = Column(String)
    approved_source = Column(String)
    decision = Column(String)
    reviewed_by = Column(String)
    notes = Column(String)
    reviewed_at = Column(DateTime)

class DailyRun(Base):
    __tablename__ = "daily_runs"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    date = Column(Date, index=True)
    status = Column(String)
    execution_time = Column(DateTime)

class ApiFetchLog(Base):
    __tablename__ = "api_fetch_logs"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(String, index=True)
    api_target = Column(String)
    fetched_at = Column(DateTime)
    status_code = Column(Integer)
    trace = Column(String)
