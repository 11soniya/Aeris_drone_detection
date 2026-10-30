import pytest
from fastapi.testclient import TestClient
from app.config import Settings
from app.main import create_app

@pytest.fixture
def settings(tmp_path):
    return Settings(_env_file=None, database_path=str(tmp_path / "events.sqlite3"), video_source="none", upload_directory=str(tmp_path / "uploads"))

@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as client:
        yield client

