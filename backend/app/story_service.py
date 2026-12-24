import json
import os

import httpx

from app.schemas import StoryRequest, StoryResponse


class StoryProviderNotConfigured(Exception):
    pass


class StoryProviderError(Exception):
    pass


async def generate_story(request: StoryRequest) -> StoryResponse:
    # Story generation can use a separate OpenAI-compatible provider (for example,
    # Qwen through OpenRouter) without changing the image-generation provider.
    # The legacy OPENAI_* variables remain supported for existing deployments.
    api_key = os.getenv("STORY_API_KEY", os.getenv("OPENAI_API_KEY", "")).strip()
    if not api_key:
        raise StoryProviderNotConfigured(
            "AI story generation is not configured. Add STORY_API_KEY to the backend environment."
        )

    base_url = os.getenv(
        "STORY_BASE_URL",
        os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
    ).rstrip("/")
    model = os.getenv("STORY_MODEL", os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    system_prompt = (
        "You are the story development engine for Anime AI. Create an original, "
        "age-appropriate animated story. Keep action cinematic and non-graphic. "
        "Return only valid JSON with keys: title, logline, characters, scenes. "
        "Each character must have name, role, appearance, personality. "
        "Create 3 scenes for a short video whose total runtime is the requested duration_seconds. "
        "Each scene must have number, title, location, action, "
        "dialogue, visual_prompt. Keep character appearances consistent in every scene. "
        "Make the story concise enough to fit the requested runtime. "
        "The visual_prompt should describe composition, lighting, environment and character "
        "continuity for an animation artist. Do not imitate a named copyrighted franchise."
    )
    user_prompt = {
        "idea": request.idea,
        "animation_style": request.animation_style,
        "tone": request.tone,
        "duration_seconds": request.duration_seconds,
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": model,
                    "temperature": 0.8,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": json.dumps(user_prompt)},
                    ],
                },
            )
            response.raise_for_status()
            payload = response.json()
            content = payload["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            parsed["animation_style"] = request.animation_style
            parsed["duration_seconds"] = request.duration_seconds
            return StoryResponse.model_validate(parsed)
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise StoryProviderError("The AI provider could not return a valid story. Please try again.") from exc
