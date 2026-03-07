from typing import List
from app.schemas import ProjectConfig

class SheetsClient:
    """
    Cliente Stub/Mock para Google Sheets.
    Simula la obtención de la matriz de configuración de proyectos.
    """
    def __init__(self):
        # A futuro necesitaría un sheets api key, spreadsheet id, etc.
        pass

    def fetch_projects_config(self) -> List[ProjectConfig]:
        # Devuelve el mismo patrón de prueba del seed del repository
        return [
            ProjectConfig(
                project_id="PROJ_001",
                project_name="Solar Alpha",
                xm_code="XM12345",
                installed_power_kw=1500.0,
                loss_pct_allowed=2.5,
                has_main_meter=True,
                has_backup_meter=False,
                has_consumption_meter=True
            ),
            ProjectConfig(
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
