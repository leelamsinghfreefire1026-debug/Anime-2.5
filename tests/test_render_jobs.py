import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.memory_store import update_render_job


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("ANIME_AI_DATABASE_PATH", str(tmp_path / "render-jobs.db"))
    monkeypatch.setenv("ANIME_AI_RENDER_DIR", str(tmp_path / "renders"))
    with TestClient(app) as test_client:
        yield test_client


def create_project(client):
    response = client.post("/api/v1/projects", json={
        "title": "Skybound",
        "logline": "An explorer finds a floating city.",
        "animation_style": "3D",
        "characters": [],
        "scenes": [{
            "number": 1,
            "location": "Cloud bridge",
            "action": "The explorer discovers a city.",
            "visual_prompt": "A floating city above the clouds.",
        }],
    })
    assert response.status_code == 201
    return response.json()["project_id"]


def test_render_job_lifecycle_and_video_delivery(client, monkeypatch):
    def fake_render(job_id, manifest_path, output_path):
        from pathlib import Path
        Path(output_path).write_bytes(b"fake-mp4")
        update_render_job(job_id, "completed")

    monkeypatch.setattr("app.main.run_render_job", fake_render)
    project_id = create_project(client)

    queued = client.post(f"/api/v1/projects/{project_id}/render")
    assert queued.status_code == 202
    job_id = queued.json()["job_id"]
    assert queued.json()["status"] == "queued"

    status = client.get(f"/api/v1/render-jobs/{job_id}")
    assert status.status_code == 200
    assert status.json()["status"] == "completed"
    assert status.json()["video_url"] == f"/api/v1/render-jobs/{job_id}/video"

    video = client.get(f"/api/v1/render-jobs/{job_id}/video")
    assert video.status_code == 200
    assert video.content == b"fake-mp4"


def test_render_job_unknown_project_returns_404(client):
    response = client.post("/api/v1/projects/unknown/render")
    assert response.status_code == 404


def test_unknown_render_job_returns_404(client):
    response = client.get("/api/v1/render-jobs/not-a-job")
    assert response.status_code == 404
