import os
from pathlib import Path

from app.memory_store import get_project
from app.storyboard_service import build_storyboard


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

    episode_duration_seconds = int(project.get("duration_seconds", 60))
    total_frames = episode_duration_seconds * FRAMES_PER_SECOND
    source_shots = storyboard["shots"]
    shots = []
    if source_shots:
        base_frames, extra_frames = divmod(total_frames, len(source_shots))
        next_start_frame = 0
        for index, shot in enumerate(source_shots):
            duration_frames = base_frames + (1 if index < extra_frames else 0)
            start_frame = next_start_frame
            end_frame = start_frame + duration_frames - 1
            shots.append({
                **shot,
                "start_frame": start_frame,
                "end_frame": end_frame,
                "duration_frames": duration_frames,
                "camera_preset": CAMERA_PRESETS.get(shot["shot_type"], "medium_tracking"),
            })
            next_start_frame = end_frame + 1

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
        "total_frames": total_frames if shots else 0,
        "episode_duration_seconds": episode_duration_seconds if shots else 0,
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
