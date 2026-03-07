import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db import Base, get_db

# Connect to in-memory SQLite database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture()
def test_db():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(test_db):
    def override_get_db():
        try:
            yield test_db
        finally:
            test_db.close()
    
    app.dependency_overrides[get_db] = override_get_db
    # Force mock seeding in test DB
    from app.services.repository import seed_mock_projects
    seed_mock_projects(test_db)
    
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "CGM Automatizacion Backend"}


def test_get_projects_contains_mocks(client):
    response = client.get("/projects")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 2
    
    project_ids = [p["project_id"] for p in data]
    assert "PROJ_001" in project_ids
    assert "PROJ_002" in project_ids

def test_get_single_project(client):
    response = client.get("/projects/PROJ_001")
    assert response.status_code == 200
    data = response.json()
    assert data["project_id"] == "PROJ_001"
    assert data["xm_code"] == "XM12345"

def test_get_nonexistent_project(client):
    response = client.get("/projects/INVALID_ID")
    assert response.status_code == 404
