from typing import Literal

from pydantic import BaseModel, Field


class StoryRequest(BaseModel):
    idea: str = Field(min_length=10, max_length=2000)
    animation_style: Literal["2D", "3D"] = "3D"
    tone: str = Field(default="adventure", min_length=2, max_length=40)
    duration_seconds: int = Field(default=60, ge=1, le=60)


class Character(BaseModel):
    name: str
    role: str
    appearance: str
    personality: str


class Scene(BaseModel):
    number: int
    title: str
    location: str
    action: str
    dialogue: str
    visual_prompt: str


class StoryResponse(BaseModel):
    title: str
    logline: str
    animation_style: Literal["2D", "3D"]
    duration_seconds: int = Field(default=60, ge=1, le=60)
    characters: list[Character]
    scenes: list[Scene]
