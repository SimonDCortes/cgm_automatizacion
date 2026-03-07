from datetime import date
import random
from typing import List
from app.schemas import HourlySeries

class QuoiaClient:
    """
    Cliente Stub/Mock para Quoia Manager.
    Simula la obtención de datos del medidor principal y de respaldo,
    y normaliza la respuesta al contrato HourlySeries.
    """
    def __init__(self, api_url: str):
        self.api_url = api_url

    def fetch_main_meter(self, project_id: str, fetch_date: date) -> HourlySeries:
        # Aquí iría un request HTTP real (ej. httpx.get) a la API de Quoia si tuviéramos docs
        # Simulación de respuesta 24 horas (kW/h)
        values = [round(random.uniform(50.0, 500.0), 2) for _ in range(24)]
        return self._normalize_to_series(
            project_id=project_id,
            fetch_date=fetch_date,
            source="quoia_main",
            values=values
        )

    def fetch_backup_meter(self, project_id: str, fetch_date: date) -> HourlySeries:
        # Simulación de respuesta del medidor de respaldo
        values = [round(random.uniform(48.0, 495.0), 2) for _ in range(24)]
        return self._normalize_to_series(
            project_id=project_id,
            fetch_date=fetch_date,
            source="quoia_backup",
            values=values
        )
        
    def _normalize_to_series(self, project_id: str, fetch_date: date, source: str, values: List[float]) -> HourlySeries:
        """
        Normaliza cualquier payload crudo de Quoia al contrato estricto de HourlySeries.
        Asegura tener exactamente 24 posiciones.
        """
        if len(values) != 24:
            # Lógica protectora: si la API no da 24, rellenamos con 0.0 o definimos missing
            missing = 24 - len(values)
            values.extend([0.0] * missing)
            
        total = round(sum(values), 2)
        
        return HourlySeries(
            project_id=project_id,
            date=fetch_date,
            source=source,
            metric="generation",
            unit="kWh",
            values=values,
            total=total,
            missing_hours=[] if len(values) == 24 else list(range(len(values)-missing, 24)),
            quality_flags=["mocked_data_quoia"]
        )
