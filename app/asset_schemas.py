from pydantic import BaseModel


class CharacterVisualAsset(BaseModel):
    asset_id: str
    character_id: str
    image_url: str
    prompt: str
    created_at: str
