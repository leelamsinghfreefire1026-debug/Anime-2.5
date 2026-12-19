from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint() -> None:
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_project_status_endpoint() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/project/status")
    assert response.status_code == 200
    payload = response.json()
    assert payload["project"] == "Anime AI"
    assert payload["stage"] == "blender-proxy-animatic"
    assert payload["capabilities"]["storyboard_builder"] == "available"
    assert payload["capabilities"]["character_reference_images"] == "available_with_ai_provider"
    assert payload["capabilities"]["character_memory"] == "available"
    assert payload["capabilities"]["three_d_generation"] == "proxy_animatic_renderer_requires_blender"
    assert payload["capabilities"]["external_audio_integration"] == "planned_import_external_audio_for_final_video"
    assert payload["capabilities"]["video_export"] == "background_render_jobs_requires_blender_worker"
