import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("ANIME_AI_DATABASE_PATH", str(tmp_path / "render-test.db"))
    with TestClient(app) as test_client:
        yield test_client


def test_render_manifest_maps_storyboard_to_frame_timeline(client):
    saved = client.post("/api/v1/projects", json={
        "title": "Skybound",
        "logline": "A young explorer discovers a floating city.",
        "animation_style": "3D",
        "duration_seconds": 60,
        "characters": [{
            "name": "Mira",
            "role": "Explorer",
            "appearance": "Short dark hair and amber eyes",
            "personality": "Curious and brave",
            "clothing": "Blue travel jacket",
        }],
        "scenes": [
            {
                "number": 1,
                "location": "Ancient forest clearing",
                "action": "Mira discovers the city.",
                "visual_prompt": "A luminous floating city above soft clouds.",
            },
            {
                "number": 2,
                "location": "Forest bridge",
                "action": "Mira walks toward the floating city.",
                "visual_prompt": "Mira crosses an ancient bridge.",
            },
            {
                "number": 3,
                "location": "Floating city",
                "action": "Mira celebrates the discovery.",
                "visual_prompt": "The city glows in the distance.",
            },
        ],
    })
    project_id = saved.json()["project_id"]

    response = client.post(f"/api/v1/projects/{project_id}/render-manifest")

    assert response.status_code == 200
    manifest = response.json()
    assert manifest["renderer"] == "blender"
    assert manifest["status"] == "manifest_ready"
    assert manifest["fps"] == 24
    assert manifest["resolution"] == {"width": 1920, "height": 1080}
    assert manifest["total_frames"] == 60 * 24
    assert manifest["episode_duration_seconds"] == 60
    assert len(manifest["shots"]) == 9
    assert manifest["shots"][0]["start_frame"] == 0
    assert manifest["shots"][0]["end_frame"] == 159
    assert manifest["shots"][0]["duration_frames"] == 160
    assert manifest["shots"][1]["start_frame"] == 160
    assert manifest["shots"][-1]["end_frame"] == 1439
    assert sum(shot["duration_frames"] for shot in manifest["shots"]) == 60 * 24
    assert manifest["shots"][0]["camera_preset"] == "wide_dolly_in"
    assert manifest["shots"][0]["animation_action"] == "look"
    assert manifest["shots"][0]["motion_intensity"] == "subtle"
    assert manifest["shots"][0]["environment_type"] == "forest"
    assert manifest["characters"][0]["clothing"] == "Blue travel jacket"
    assert any("not a rendered video" in note for note in manifest["notes"])


def test_render_manifest_returns_404_for_unknown_project(client):
    response = client.post("/api/v1/projects/missing/render-manifest")
    assert response.status_code == 404


@pytest.mark.parametrize("duration_seconds", [15, 30, 45, 60])
def test_render_manifest_respects_selected_duration(client, duration_seconds):
    saved = client.post("/api/v1/projects", json={"title": "Timed short", "logline": "A concise animated story.", "animation_style": "2D", "duration_seconds": duration_seconds, "scenes": [{"number": 1, "location": "Studio", "action": "A character notices a glowing object.", "visual_prompt": "A character in a softly lit studio."}]})
    assert saved.status_code == 201
    project_id = saved.json()["project_id"]
    manifest = client.post(f"/api/v1/projects/{project_id}/render-manifest").json()
    assert manifest["episode_duration_seconds"] == duration_seconds
    assert manifest["total_frames"] == duration_seconds * 24
    assert sum(shot["duration_frames"] for shot in manifest["shots"]) == duration_seconds * 24
    assert manifest["shots"][-1]["end_frame"] == duration_seconds * 24 - 1


def test_project_rejects_duration_over_one_minute(client):
    response = client.post("/api/v1/projects", json={"title": "Too long", "logline": "This should be rejected.", "duration_seconds": 61})
    assert response.status_code == 422
