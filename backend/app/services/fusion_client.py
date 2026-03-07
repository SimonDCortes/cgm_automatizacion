from datetime import date
import random
from typing import List
from app.schemas import HourlySeries

class FusionClient:
    """
    Cliente Stub/Mock para Fusion Solar.
    Simula la obtención de datos de los inversores.
    """
    def __init__(self, api_url: str):
        self.api_url = api_url

    def fetch_inverters_generation(self, project_id: str, fetch_date: date) -> HourlySeries:
        # Aquí iría el auth complex y polling de Fusion Solar
        # Simulación realista de inversores solares: 0 de noche, campana de Gauss de día.
        values = []
        for hour in range(24):
            if hour < 6 or hour > 18:
                values.append(0.0)
            else:
                values.append(round(random.uniform(10.0, 450.0), 2))
                
        return self._normalize_to_series(
            project_id=project_id,
            fetch_date=fetch_date,
            source="fusion_inverters",
            values=values
        )

    def _normalize_to_series(self, project_id: str, fetch_date: date, source: str, values: List[float]) -> HourlySeries:
        total = round(sum(values), 2)
        return HourlySeries(
            project_id=project_id,
            date=fetch_date,
            source=source,
            metric="generation",
            unit="kWh",
            values=values,
            total=total,
            missing_hours=[],
            quality_flags=["mocked_data_fusion"]
        )
