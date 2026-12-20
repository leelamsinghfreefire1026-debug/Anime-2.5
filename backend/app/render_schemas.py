from typing import Literal

from pydantic import BaseModel, Field


class RenderShot(BaseModel):
    shot_number: int
    scene_number: int
    shot_type: str
    start_frame: int
    end_frame: int
    duration_frames: int
    camera_preset: str
    camera_direction: str
    visual_prompt: str
    animation_action: Literal["idle", "look", "gesture", "walk", "run", "jump", "celebrate"] = "idle"
    motion_intensity: Literal["subtle", "moderate", "energetic"] = "subtle"
    environment_type: Literal["studio", "forest", "city", "desert", "fantasy"] = "studio"
    dialogue: str = ""


class RenderManifestResponse(BaseModel):
    project_id: str
    title: str
    animation_style: str
    renderer: str = "blender"
    status: str = "manifest_ready"
    fps: int = Field(default=24, ge=1, le=120)
    resolution: dict[str, int]
    total_frames: int
    episode_duration_seconds: int = Field(default=0, ge=0, le=60)
    characters: list[dict[str, str]]
    shots: list[RenderShot]
    notes: list[str]
