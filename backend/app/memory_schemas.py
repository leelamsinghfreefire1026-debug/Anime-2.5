from typing import Literal
from pydantic import BaseModel, Field


class CharacterProfileCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    role: str = Field(min_length=1, max_length=120)
    appearance: str = Field(min_length=5, max_length=1200)
    personality: str = Field(min_length=3, max_length=800)
    clothing: str = Field(default="", max_length=800)
    voice_notes: str = Field(default="", max_length=500)


class CharacterProfile(CharacterProfileCreate):
    id: str
    created_at: str
    updated_at: str


class ProjectSaveRequest(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    logline: str = Field(min_length=1, max_length=1200)
    animation_style: Literal["2D", "3D"] = "3D"
    duration_seconds: int = Field(default=60, ge=1, le=60)
    characters: list[CharacterProfileCreate] = Field(default_factory=list, max_length=30)
    scenes: list[dict] = Field(default_factory=list, max_length=50)


class ProjectSaveResponse(BaseModel):
    project_id: str
    title: str
    character_ids: list[str]
    saved: bool


class StoryboardShot(BaseModel):
    shot_number: int
    scene_number: int
    shot_type: Literal["establishing", "medium", "close_up"]
    camera_direction: str
    visual_prompt: str
    animation_action: Literal["idle", "look", "gesture", "walk", "run", "jump", "celebrate"] = "idle"
    motion_intensity: Literal["subtle", "moderate", "energetic"] = "subtle"
    environment_type: Literal["studio", "forest", "city", "desert", "fantasy"] = "studio"
    dialogue: str = ""


class StoryboardResponse(BaseModel):
    project_id: str
    shots: list[StoryboardShot]
