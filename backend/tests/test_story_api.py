from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_story_request_rejects_too_short_idea() -> None:
    response = client.post(
        "/api/v1/stories/generate",
        json={"idea": "tiny", "animation_style": "3D"},
    )
    assert response.status_code == 422


def test_story_generation_reports_missing_provider_key(monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    response = client.post(
        "/api/v1/stories/generate",
        json={
            "idea": "A young inventor finds a mysterious floating city.",
            "animation_style": "3D",
            "tone": "adventure",
            "episode_minutes": 3,
        },
    )
    assert response.status_code == 503
    assert "OPENAI_API_KEY" in response.json()["detail"]
