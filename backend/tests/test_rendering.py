import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("ANIME_AI_DATABASE_PATH", str(tmp_path / "render-test.db"))
    monkeypatch.setenv("ANIME_AI_RENDER_DIR", str(tmp_path / "renders"))
    with TestClient(app) as test_client:
        yield test_client


def saved_project(client):
    response = client.post("/api/v1/projects", json={
        "title": "Skybound", "logline": "Two friends explore a floating city.",
        "animation_style": "3D",
        "characters": [{
            "name": "Mira", "role": "Explorer",
            "appearance": "Short dark hair and bright amber eyes",
            "personality": "Curious and brave", "clothing": "Blue travel jacket",
        }],
        "scenes": [{
            "number": 1, "title": "First sight", "location": "Cloud bridge",
            "action": "Mira discovers a floating city.",
            "dialogue": "We found it!", "visual_prompt": "A bright city above clouds.",
        }],
    })
    assert response.status_code == 201
    return response.json()["project_id"]


def test_render_manifest_has_contiguous_frame_ranges(client):
    project_id = saved_project(client)
    response = client.post(f"/api/v1/projects/{project_id}/render-manifest")
    assert response.status_code == 200
    manifest = response.json()
    assert manifest["renderer"] == "blender"
    assert manifest["fps"] == 24
    assert len(manifest["shots"]) == 3
    assert manifest["shots"][0]["start_frame"] == 0
    for previous, current in zip(manifest["shots"], manifest["shots"][1:]):
        assert current["start_frame"] == previous["end_frame"] + 1
    assert manifest["total_frames"] == manifest["shots"][-1]["end_frame"] + 1


def test_render_job_reports_missing_blender_worker(client, monkeypatch):
    monkeypatch.setenv("BLENDER_EXECUTABLE", "anime-ai-blender-not-installed")
    project_id = saved_project(client)
    response = client.post(f"/api/v1/projects/{project_id}/render")
    assert response.status_code == 202
    job = response.json()
    assert job["status"] == "queued"

    status = client.get(f"/api/v1/render-jobs/{job['job_id']}")
    assert status.status_code == 200
    assert status.json()["status"] == "failed"
    assert "Blender executable was not found" in status.json()["error"]



def test_render_manifest_discovers_optional_character_model(client, tmp_path, monkeypatch):
    model_dir = tmp_path / "models"
    model_dir.mkdir()
    monkeypatch.setenv("ANIME_AI_MODEL_DIR", str(model_dir))
    response = client.post("/api/v1/projects", json={
        "title": "Model test", "logline": "A character model test.",
        "animation_style": "3D",
        "characters": [{
            "name": "Mira", "role": "Explorer",
            "appearance": "Short dark hair and amber eyes",
            "personality": "Curious and brave",
        }],
        "scenes": [{
            "number": 1, "title": "Arrival", "location": "Studio",
            "action": "Mira enters the scene.",
            "visual_prompt": "A character enters a bright studio.",
        }],
    })
    assert response.status_code == 201
    character_id = response.json()["character_ids"][0]
    (model_dir / f"{character_id}.glb").write_bytes(b"placeholder model file")

    manifest_response = client.post(
        f"/api/v1/projects/{response.json()['project_id']}/render-manifest"
    )
    assert manifest_response.status_code == 200
    assert manifest_response.json()["characters"][0]["model_asset"] == f"{character_id}.glb"


def test_character_model_upload_validates_and_registers_glb(client, tmp_path, monkeypatch):
    model_dir = tmp_path / "uploaded-models"
    monkeypatch.setenv("ANIME_AI_MODEL_DIR", str(model_dir))
    character_response = client.post("/api/v1/characters", json={
        "name": "Mira", "role": "Explorer",
        "appearance": "Short dark hair and amber eyes",
        "personality": "Curious and brave",
    })
    assert character_response.status_code == 201
    character_id = character_response.json()["id"]

    invalid = client.put(
        f"/api/v1/characters/{character_id}/model?format=glb",
        content=b"not a glb file",
    )
    assert invalid.status_code == 400

    valid = client.put(
        f"/api/v1/characters/{character_id}/model?format=glb",
        content=b"glTF" + b"\\x02\\x00\\x00\\x00" + b"\\x0c\\x00\\x00\\x00" + b"{}  ",
    )
    assert valid.status_code == 200
    assert valid.json()["model_asset"] == f"{character_id}.glb"
    assert (model_dir / f"{character_id}.glb").read_bytes().startswith(b"glTF")


def test_character_model_upload_rejects_unknown_character_and_format(client):
    missing = client.put("/api/v1/characters/missing/model?format=glb", content=b"glTF")
    assert missing.status_code == 404
    response = client.post("/api/v1/characters", json={
        "name": "Mira", "role": "Explorer",
        "appearance": "Short dark hair and amber eyes",
        "personality": "Curious and brave",
    })
    character_id = response.json()["id"]
    unsupported = client.put(
        f"/api/v1/characters/{character_id}/model?format=obj", content=b"anything"
    )
    assert unsupported.status_code == 415


def test_render_manifest_selects_2d_renderer(client):
    response = client.post("/api/v1/projects", json={
        "title": "Paper Sky", "logline": "A 2D animation test.",
        "animation_style": "2D", "characters": [],
        "scenes": [{"number": 1, "title": "Arrival", "location": "Forest",
                    "action": "The hero walks through the forest.",
                    "visual_prompt": "A hand-drawn forest scene."}],
    })
    assert response.status_code == 201
    manifest = client.post(f"/api/v1/projects/{response.json()['project_id']}/render-manifest").json()
    assert manifest["renderer"] == "2d_cutout"
    assert manifest["shots"][0]["environment_type"] == "forest"


def test_2d_render_job_dispatches_to_cutout_renderer(client, monkeypatch):
    from pathlib import Path
    from app.memory_store import get_render_job
    from app.render_job_service import queue_render, run_render_job

    response = client.post("/api/v1/projects", json={
        "title": "Paper Sky", "logline": "A 2D animation test.",
        "animation_style": "2D", "characters": [],
        "scenes": [{"number": 1, "title": "Arrival", "location": "Forest",
                    "action": "The hero walks through the forest.",
                    "visual_prompt": "A hand-drawn forest scene."}],
    })
    project_id = response.json()["project_id"]
    manifest = client.post(f"/api/v1/projects/{project_id}/render-manifest").json()
    job = queue_render(project_id, manifest)
    calls = []
    def fake_run(command, **kwargs):
        calls.append(command)
        Path(job["output_path"]).write_bytes(b"fake-silent-mp4")
        class Result:
            returncode, stderr, stdout = 0, "", ""
        return Result()
    monkeypatch.setattr("app.render_job_service.subprocess.run", fake_run)
    run_render_job(job["id"], job["manifest_path"], job["output_path"])
    assert calls[0][1].endswith("render_2d.py")
    assert get_render_job(job["id"])["status"] == "completed"
