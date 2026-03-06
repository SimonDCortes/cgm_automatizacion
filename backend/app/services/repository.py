from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from typing import List, Optional
from datetime import date
from app.models import Project, ReviewDecision
from app.schemas import ProjectConfig, ApproveSourceRequest, MarkManualRequest, HourlySeries
from datetime import datetime

class RepositoryError(Exception):
    pass

def get_all_projects(db: Session) -> List[Project]:
    try:
        return db.query(Project).all()
    except SQLAlchemyError as e:
        raise RepositoryError(f"Database error: {str(e)}")

def get_project_by_id(db: Session, project_id: str) -> Optional[Project]:
    try:
        return db.query(Project).filter(Project.project_id == project_id).first()
    except SQLAlchemyError as e:
        raise RepositoryError(f"Database error: {str(e)}")

def seed_mock_projects(db: Session):
    """Seed inicial para que el frontend pueda arrancar en Fase 3 sin API real de Google Sheets"""
    mock_projects = [
        Project(
            project_id="PROJ_001",
            project_name="Solar Alpha",
            xm_code="XM12345",
            installed_power_kw=1500.0,
            loss_pct_allowed=2.5,
            has_main_meter=True,
            has_backup_meter=False,
            has_consumption_meter=True
        ),
        Project(
            project_id="PROJ_002",
            project_name="Solar Beta",
            xm_code="XM67890",
            installed_power_kw=2000.0,
            loss_pct_allowed=2.0,
            has_main_meter=True,
            has_backup_meter=True,
            has_consumption_meter=False
        )
    ]
    try:
        # Solo insertamos si está vacío
        if db.query(Project).count() == 0:
            for p in mock_projects:
                db.add(p)
            db.commit()
    except SQLAlchemyError as e:
        db.rollback()
        raise RepositoryError(f"Error seeding mock projects: {str(e)}")

def get_pending_review_projects(db: Session, target_date: date) -> List[str]:
    # Simula la devolución de proyectos que están en estado REQUIERE_REVISION_HUMANA
    return ["PROJ_001"]

def get_raw_data(project_id: str, target_date: date) -> List[HourlySeries]:
    # Mock de llamada a las APIs directamente sin caché por ahora (Fase 5 base)
    from app.services.quoia_client import QuoiaClient
    from app.services.fusion_client import FusionClient
    from app.config import settings
    
    q_client = QuoiaClient(settings.QUOIA_API_URL or "http://mock.quoia")
    f_client = FusionClient(settings.FUSION_API_URL or "http://mock.fusion")
    
    return [
        q_client.fetch_main_meter(project_id, target_date),
        q_client.fetch_backup_meter(project_id, target_date),
        f_client.fetch_inverters_generation(project_id, target_date)
    ]

def get_status(project_id: str, target_date: date) -> dict:
    return {
        "project_id": project_id,
        "date": str(target_date),
        "status": "REQUIERE_REVISION_HUMANA",
        "human_approval_required": True,
        "reason": "Simulación: Discrepancia del 6% entre inversores y medidor."
    }

def retry_fetch(project_id: str, target_date: date) -> dict:
    return {"message": "Reintento de descarga encolado", "project_id": project_id, "date": str(target_date)}

def approve_source(db: Session, project_id: str, payload: ApproveSourceRequest) -> dict:
    try:
        decision = ReviewDecision(
            project_id=project_id,
            date=payload.date,
            suggested_source="fusion_inverters", # Mock de sugerido previamente por el validador
            approved_source=payload.approved_source,
            decision="approved",
            reviewed_by=payload.reviewed_by,
            notes=payload.notes,
            reviewed_at=datetime.utcnow()
        )
        db.add(decision)
        db.commit()
        return {"message": "Fuente aprobada exitosamente."}
    except SQLAlchemyError as e:
        db.rollback()
        raise RepositoryError(f"Error saving decision: {str(e)}")

def mark_manual(db: Session, project_id: str, payload: MarkManualRequest) -> dict:
    try:
        decision = ReviewDecision(
            project_id=project_id,
            date=payload.date,
            suggested_source="quoia_main", 
            approved_source="manual",
            decision="manual_upload",
            reviewed_by=payload.reviewed_by,
            notes=payload.notes,
            reviewed_at=datetime.utcnow()
        )
        db.add(decision)
        db.commit()
        return {"message": "Proyecto marcado para requerir archivo manual."}
    except SQLAlchemyError as e:
        db.rollback()
        raise RepositoryError(f"Error marking as manual: {str(e)}")

def trigger_daily_run(target_date: date) -> dict:
    from app.jobs.daily_job import run_daily_extraction
    # En producción este endpoint podría desencadenar la misma lógica asíncrona
    # Por el bien del MVP, devolvemos notificación de activación
    return {"message": "Job diario desencadenado manualmente", "target_date": str(target_date)}

def process_manual_upload() -> dict:
    return {"message": "Archivo base procesado simuladamente", "status": "success"}

def generate_xm_reports(target_date: date) -> dict:
    return {
        "message": f"Reportes JSON y ZIP generados para fecha {target_date}.",
        "report_id": "REP-83719"
    }

def get_xm_report_download(report_id: str) -> dict:
    return {"message": f"Aquí iría la descarga binaria (FileResponse) del zip para {report_id}."}
