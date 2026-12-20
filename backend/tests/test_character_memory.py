import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("ANIME_AI_DATABASE_PATH", str(tmp_path / "test-anime-ai.db"))
    with TestClient(app) as test_client:
        yield test_client


def test_character_profile_can_be_created_and_reused(client):
    response = client.post("/api/v1/characters", json={
        "name": "Mira", "role": "Inventor",
        "appearance": "Short dark hair and amber eyes",
        "personality": "Curious and determined",
        "clothing": "Blue travel jacket",
    })
    assert response.status_code == 201
    profile = response.json()
    assert profile["id"]
    fetched = client.get(f'/api/v1/characters/{profile["id"]}')
    assert fetched.status_code == 200
    assert fetched.json()["clothing"] == "Blue travel jacket"


def test_project_save_and_storyboard_builder(client):
    response = client.post("/api/v1/projects", json={
        "title": "Cloud City", "logline": "An inventor discovers a hidden city.",
        "animation_style": "3D",
        "characters": [{
            "name": "Mira", "role": "Inventor",
            "appearance": "Short dark hair and amber eyes",
            "personality": "Curious and determined",
            "clothing": "Blue travel jacket",
        }],
        "scenes": [{
            "number": 1, "title": "Discovery", "location": "Sky bridge",
            "action": "Mira discovers the city.", "dialogue": "What is this place?",
            "visual_prompt": "A floating city above the clouds.",
        }],
    })
    assert response.status_code == 201
    project_id = response.json()["project_id"]
    board = client.post(f"/api/v1/projects/{project_id}/storyboard")
    assert board.status_code == 200
    assert len(board.json()["shots"]) == 3
    assert "Blue travel jacket" in board.json()["shots"][0]["visual_prompt"]


def test_missing_project_storyboard_returns_404(client):
    response = client.post("/api/v1/projects/not-a-project/storyboard")
    assert response.status_code == 404
