import base64
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import httpx

from app.memory_store import create_character_asset


class AssetProviderNotConfigured(Exception):
    pass


class AssetProviderError(Exception):
    pass


def build_character_reference_prompt(character: dict) -> str:
    return (
        "Create a clean professional anime character model reference sheet for an original "
        "fictional animated character. Show the same character in full-body front, side, "
        "and back views, plus one small expressive face portrait. Plain light neutral studio "
        "background, even lighting, clear silhouette, readable clothing construction, "
        "consistent proportions and facial features across every view. No text, labels, "
        "watermarks, logos, extra people, weapons, or graphic content. "
        f"Character name: {character['name']}. Role: {character['role']}. "
        f"Appearance: {character['appearance']}. Personality: {character['personality']}. "
        f"Clothing: {character['clothing'] or 'Design a simple outfit that fits the role.'}. "
        "Keep the design age-appropriate and suitable for a general audience."
    )


async def generate_character_reference(character: dict) -> dict:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise AssetProviderNotConfigured(
            "Character image generation is not configured. Add OPENAI_API_KEY to the backend environment."
        )

    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-1")
    prompt = build_character_reference_prompt(character)
    try:
        async with httpx.AsyncClient(timeout=180.0) as client:
            response = await client.post(
                f"{base_url}/images/generations",
                headers={"Authorization": f"Bearer {api_key}"},
                json={"model": model, "prompt": prompt, "size": "1024x1024", "n": 1},
            )
            response.raise_for_status()
            payload = response.json()
            encoded = payload["data"][0]["b64_json"]
            image_bytes = base64.b64decode(encoded, validate=True)
            if not image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ValueError("Image provider did not return a PNG image.")
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise AssetProviderError(
            "The image provider could not create a valid character reference. Please try again."
        ) from exc

    asset_id = str(uuid.uuid4())
    filename = f"{asset_id}.png"
    asset_dir = Path(os.getenv("ANIME_AI_ASSET_DIR", "anime_ai_assets"))
    asset_dir.mkdir(parents=True, exist_ok=True)
    (asset_dir / filename).write_bytes(image_bytes)
    record = create_character_asset(character["id"], asset_id, filename, prompt)
    return {
        "asset_id": asset_id,
        "character_id": character["id"],
        "image_url": f"/assets/{filename}",
        "prompt": prompt,
        "created_at": record["created_at"],
    }
