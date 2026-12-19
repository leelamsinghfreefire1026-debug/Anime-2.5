import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("ANIME_AI_DATABASE_PATH", str(tmp_path / "test-assets.db"))
    monkeypatch.setenv("ANIME_AI_ASSET_DIR", str(tmp_path / "assets"))
    with TestClient(app) as test_client:
        yield test_client


def test_character_reference_requires_provider_key(client, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    created = client.post("/api/v1/characters", json={
        "name": "Mira", "role": "Inventor",
        "appearance": "Short dark hair and amber eyes",
        "personality": "Curious and determined",
        "clothing": "Blue travel jacket",
    })
    assert created.status_code == 201
    character_id = created.json()["id"]
    response = client.post(f"/api/v1/characters/{character_id}/reference-image")
    assert response.status_code == 503
    assert "OPENAI_API_KEY" in response.json()["detail"]
