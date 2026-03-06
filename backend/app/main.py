from fastapi import FastAPI
from app.api.routes import router as api_router
from app.db import engine, Base, SessionLocal
from app.services.repository import seed_mock_projects
from contextlib import asynccontextmanager

# Crea las tablas en SQLite al iniciar si no existen
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="CGM Automatizacion Backend",
    description="Backend orquestador para reportes de energia a XM",
    version="0.1.0"
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Inicialización antes de arrancar la API
    db = SessionLocal()
    try:
        seed_mock_projects(db)
    finally:
        db.close()
        
    yield
    # Limpieza al apagar la API

app = FastAPI(
    title="CGM Automatizacion Backend",
    description="Backend orquestador para reportes de energia a XM",
    version="0.1.0",
    lifespan=lifespan
)

# Registrar todos los endpoints
app.include_router(api_router)

@app.get("/")
def root():
    return {"message": "API de CGM en ejecución. Revisa /docs para Swagger."}
