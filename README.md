# Anime AI Backend

FastAPI backend for project status and AI-assisted story planning.

## Run locally

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements-dev.txt
```

Copy `backend/.env.example` to `backend/.env`, then set your own `OPENAI_API_KEY`. Load those values into your shell before starting the server. Do not commit real credentials.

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
  "animation_style": "3D",
  "tone": "adventure",
  "episode_minutes": 3
}
```

The endpoint returns a title, logline, character descriptions and three scenes with dialogue and visual direction. The provider is configured through `OPENAI_BASE_URL`, `OPENAI_MODEL` and `OPENAI_API_KEY`.

Run tests:

```bash
PYTHONPATH=backend pytest backend/tests
```

This service plans stories only. It does not render animation or export video.
