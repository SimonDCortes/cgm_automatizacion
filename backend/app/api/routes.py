from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from datetime import date
from app.db import get_db
from app.schemas import ProjectConfig, HourlySeries, ApproveSourceRequest, MarkManualRequest
from app.services import repository

router = APIRouter()

@router.get("/health", summary="Health Check")
def health_check():
    """Endpoint básico para monitoreo de estado de la API."""
    return {"status": "ok", "service": "CGM Automatizacion Backend"}

@router.get("/projects", response_model=List[ProjectConfig], summary="Listar todos los proyectos")
def get_projects(db: Session = Depends(get_db)):
    """Retorna la lista de proyectos cacheados/vigentes."""
    try:
        projects = repository.get_all_projects(db)
        return projects
    except repository.RepositoryError as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/projects/{project_id}", response_model=ProjectConfig, summary="Detalle de proyecto")
def get_project(project_id: str, db: Session = Depends(get_db)):
    """Retorna la configuración técnica de un proyecto específico."""
    try:
        project = repository.get_project_by_id(db, project_id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        return project
    except repository.RepositoryError as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/projects/pending-review", summary="Proyectos pendientes de revisión")
def get_pending_review(target_date: date, db: Session = Depends(get_db)):
    """Obtiene los IDs de proyectos que requieren revisión humana en una fecha dada."""
    try:
        project_ids = repository.get_pending_review_projects(db, target_date)
        return {"date": target_date, "pending_project_ids": project_ids}
    except repository.RepositoryError as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/projects/{project_id}/raw-data", response_model=List[HourlySeries], summary="Datos crudos por fuente")
def get_raw_data(project_id: str, target_date: date):
    """Obtiene las series horarias descargadas para un proyecto (inversores vs medidores)."""
    try:
        return repository.get_raw_data(project_id, target_date)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/status/{project_id}", summary="Estado diario del proyecto")
def get_status(project_id: str, target_date: date):
    """Devuelve el estatus de validación (AUTO_OK, REQUIERE_REVISION_HUMANA, etc)."""
    try:
        return repository.get_status(project_id, target_date)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/projects/{project_id}/retry-fetch", summary="Reintentar descarga de APIs")
def retry_fetch(project_id: str, target_date: date):
    """Fuerza volver a invocar las APIs para un proyecto en caso de error previo."""
    try:
        return repository.retry_fetch(project_id, target_date)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/projects/{project_id}/approve-source", summary="Aprobar fuente de datos")
def approve_source(project_id: str, payload: ApproveSourceRequest, db: Session = Depends(get_db)):
    """Operador elige la fuente oficial a remitir a XM."""
    try:
        return repository.approve_source(db, project_id, payload)
    except repository.RepositoryError as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/projects/{project_id}/mark-manual", summary="Marcar para carga manual")
def mark_manual(project_id: str, payload: MarkManualRequest, db: Session = Depends(get_db)):
    """En caso de que no sirvan los inversores ni medidores, forzar petición de archivo manual."""
    try:
        return repository.mark_manual(db, project_id, payload)
    except repository.RepositoryError as e:
        raise HTTPException(status_code=500, detail=str(e))
