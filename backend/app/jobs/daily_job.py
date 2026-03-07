import logging
from datetime import datetime
from app.db import SessionLocal
from app.models import DailyRun

logger = logging.getLogger(__name__)

def run_daily_extraction():
    """
    Simula la ejecución del job diario a primera hora de la mañana.
    Aquí es donde el Backend orquestador llamará iterativamente
    a Quoia y Fusion Solar para todos los proyectos, guardándolos en DB
    y luego activando las reglas de XM del Validador.
    """
    logger.info("Iniciando Job Diario de extracción de datos CGM...")
    db = SessionLocal()
    try:
        # 1. Registrar inicio de ejecución
        run_record = DailyRun(
            date=datetime.utcnow().date(),
            status="running",
            execution_time=datetime.utcnow()
        )
        db.add(run_record)
        db.commit()
        
        # 2. Aquí iría la lógica pesada: loop a los projects > fetch_apis > guardar en hourly_data
        # Por ahora lo simulamos
        logger.info("Simulando peticiones a Quoia y Fusion... OK")
        
        # 3. Marcar éxito
        run_record.status = "success"
        db.commit()
        logger.info("Job Diario completado con éxito.")
    except Exception as e:
        db.rollback()
        logger.error(f"Error en el Job Diario: {str(e)}")
        # Implementar updates de status a 'failed' en un caso real
    finally:
        db.close()
