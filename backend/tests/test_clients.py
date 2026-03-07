from datetime import date
from app.services.quoia_client import QuoiaClient
from app.services.fusion_client import FusionClient
from app.services.sheets_client import SheetsClient
from app.schemas import HourlySeries, ProjectConfig

def test_quoia_client_mock():
    client = QuoiaClient(api_url="http://mock.api")
    result = client.fetch_main_meter("PROJ_001", date(2023, 10, 1))
    
    assert isinstance(result, HourlySeries)
    assert len(result.values) == 24
    assert result.source == "quoia_main"
    assert result.metric == "generation"
    assert "mocked_data_quoia" in result.quality_flags

def test_fusion_client_mock():
    client = FusionClient(api_url="http://mock.api")
    result = client.fetch_inverters_generation("PROJ_001", date(2023, 10, 1))
    
    assert isinstance(result, HourlySeries)
    assert len(result.values) == 24
    assert result.source == "fusion_inverters"
    # test_night_hours (0 to 5) are 0.0
    for i in range(0, 6):
        assert result.values[i] == 0.0

def test_sheets_client_mock():
    client = SheetsClient()
    projects = client.fetch_projects_config()
    
    assert len(projects) > 0
    assert isinstance(projects[0], ProjectConfig)
    assert projects[0].project_id == "PROJ_001"
