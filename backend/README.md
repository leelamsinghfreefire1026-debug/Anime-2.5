# Anime AI Backend

FastAPI backend for project status and AI-assisted story planning.

## Run locally

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements-dev.txt
```

Copy `backend/.env.example` to `backend/.env`, then set `STORY_API_KEY` to your provider key. The example is configured for Qwen3 Instruct through OpenRouter's OpenAI-compatible API:

- `STORY_BASE_URL=https://openrouter.ai/api/v1`
- `STORY_MODEL=qwen/qwen3-235b-a22b-2507:free`

The free route has provider-dependent rate limits and may occasionally be unavailable. The backend keeps the key server-side; never put it in the Android app or commit it.

Story generation uses `STORY_API_KEY`, `STORY_BASE_URL` and `STORY_MODEL`. These take priority over the legacy `OPENAI_API_KEY`, `OPENAI_BASE_URL` and `OPENAI_MODEL` settings, which remain supported as a fallback.

Character reference-image generation continues to use the separate `OPENAI_API_KEY`, `OPENAI_BASE_URL` and `OPENAI_IMAGE_MODEL` settings. A Qwen text endpoint does not automatically provide image generation.

Start the API:

```bash
uvicorn app.main:app --app-dir backend --reload
```

- Health: `http://127.0.0.1:8000/health`
- API docs: `http://127.0.0.1:8000/docs`
- Project status: `http://127.0.0.1:8000/api/v1/project/status`
- Generate story: `POST /api/v1/stories/generate`

Example request:

```json
{
  "idea": "A young inventor discovers a floating city hidden above the clouds.",
  "animation_style": "2D",
  "tone": "adventure",
  "episode_minutes": 3
}
```

The endpoint returns a title, logline, character descriptions and three scenes with dialogue and visual direction.

Run tests:

```bash
PYTHONPATH=backend pytest backend/tests
```

This service plans stories only. It does not render animation or export video.
