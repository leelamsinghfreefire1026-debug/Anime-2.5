import os
from pathlib import Path

from app.memory_store import get_project
from app.storyboard_service import build_storyboard


SHOT_DURATION_SECONDS = 4
FRAMES_PER_SECOND = 24
RESOLUTION = {"width": 1920, "height": 1080}

CAMERA_PRESETS = {
    "establishing": "wide_dolly_in",
    "medium": "medium_tracking",
    "close_up": "close_up_push_in",
}


def build_render_manifest(project_id: str) -> dict | None:
    project = get_project(project_id)
    if project is None:
        return None

    storyboard = build_storyboard(project_id)
    if storyboard is None:
        return None

    duration_frames = SHOT_DURATION_SECONDS * FRAMES_PER_SECOND
    shots = []
    for index, shot in enumerate(storyboard["shots"]):
        start_frame = index * duration_frames
        shots.append({
            **shot,
            "start_frame": start_frame,
            "end_frame": start_frame + duration_frames - 1,
            "duration_frames": duration_frames,
            "camera_preset": CAMERA_PRESETS.get(shot["shot_type"], "medium_tracking"),
        })

    model_dir = Path(os.getenv("ANIME_AI_MODEL_DIR", "anime_ai_models"))
    characters = []
    for character in project["characters"]:
        item = {
            "name": character["name"],
            "role": character["role"],
            "appearance": character["appearance"],
            "clothing": character["clothing"],
        }
        # Optional model convention: <character-id>.glb/.gltf/.fbx in model_dir.
        for suffix in (".glb", ".gltf", ".fbx"):
            filename = f"{character['id']}{suffix}"
            if (model_dir / filename).is_file():
                item["model_asset"] = filename
                break
        characters.append(item)

    return {
        "project_id": project_id,
        "title": project["title"],
        "animation_style": project["animation_style"],
        "renderer": "2d_cutout" if project["animation_style"] == "2D" else "blender",
        "status": "manifest_ready",
        "fps": FRAMES_PER_SECOND,
        "resolution": RESOLUTION,
        "total_frames": len(shots) * duration_frames,
        "characters": characters,
        "shots": shots,
        "notes": [
            "This is a render plan, not a rendered video.",
            "Shot motion cues are broad animation directions inferred from each scene description.",
            "Optional rigged models load from ANIME_AI_MODEL_DIR when a matching character-id GLB, GLTF or FBX file exists.",
            "Characters without an imported model use procedural proxy geometry.",
            "A Blender worker must consume this manifest to create frames and an MP4.",
        ],
    }
