# Anime AI

Anime AI is an Android-first project for building original 2D and 3D animated stories from text prompts.

## Implemented so far

- Expo + React Native + TypeScript mobile app.
- Story creation screen with 2D / 3D style and mood selection.
- FastAPI story-generation endpoint with a configurable OpenAI-compatible provider.
- SQLite-backed character profiles with stable IDs and editable appearance, clothing, personality and optional voice-direction notes for external voice tools.
- Project saving that stores story scenes and links reusable character profiles.
- Storyboard builder that expands each saved scene into establishing, medium and close-up shot directions.
- Character reference-sheet image generation endpoint using an OpenAI-compatible Images API.
- Blender proxy animatic renderer that turns a render manifest into a basic 3D MP4 preview (requires Blender on a render machine).
- Generated PNG assets are saved on the backend and exposed through an asset URL.
- Mobile controls to save a story, generate character reference sheets, request its storyboard, start a Blender preview render, refresh render status and open a completed MP4.
- Backend API tests and GitHub Actions test workflow.

## API endpoints

- `POST /api/v1/stories/generate` — generate a story (requires `OPENAI_API_KEY`).
- `POST /api/v1/characters` — create a reusable character profile.
- `GET /api/v1/characters` and `GET /api/v1/characters/{id}` — list or retrieve profiles.
- `PUT /api/v1/characters/{id}` — update a profile.
- `POST /api/v1/projects` — save a story, scenes and their character profiles.
- `POST /api/v1/projects/{id}/storyboard` — build shot directions for a saved project.
- `POST /api/v1/projects/{id}/render-manifest` — create a frame-timed render plan for Blender.
- `POST /api/v1/projects/{id}/render` — queue a background Blender render job.
- `GET /api/v1/render-jobs/{job_id}` — check render status.
- `GET /api/v1/render-jobs/{job_id}/video` — retrieve a completed MP4.
- `POST /api/v1/characters/{id}/reference-image` — generate a character model reference sheet (requires an image-capable provider).
- `GET /api/v1/characters/{id}/assets` — list a character's saved reference images.
- `GET /assets/{filename}` — serve a generated PNG asset.

## Provider and storage configuration

Copy `backend/.env.example` to a local environment file and configure:

- `OPENAI_API_KEY` — provider credential. Keep it on the backend; never put it in the mobile app or commit it.
- `OPENAI_BASE_URL` — OpenAI-compatible API base URL.
- `OPENAI_MODEL` — text model used for story generation.
- `OPENAI_IMAGE_MODEL` — image model used for character reference sheets (default: `gpt-image-1`).
- `ANIME_AI_DATABASE_PATH` — SQLite database file path.
- `ANIME_AI_ASSET_DIR` — directory for generated PNG assets.
- `BLENDER_EXECUTABLE` — Blender executable path on the render machine (default: `blender`).
- `ANIME_AI_RENDER_DIR` — directory for render manifests and MP4 output (default: `anime_ai_renders`).

The backend uses SQLite and local file storage for this prototype. Deployments must use durable storage or assets/database files can be lost when a host is recycled. A managed PostgreSQL and object-storage migration is a later milestone.

## Blender proxy animatic

After requesting a render manifest, save the JSON as `manifest.json` and run this from the repository root on a machine with Blender installed:

```bash
blender -b --python backend/rendering/blender_animatic.py -- manifest.json output/preview.mp4
```

This produces a primitive-character proxy preview and a `.blend` project, not final rigged character animation. See `backend/rendering/README.md` for details. Blender runs on the rendering machine; it is not needed on the Android phone.

## Architecture

- **Mobile:** React Native + Expo
- **API:** Python + FastAPI
- **Current persistence:** SQLite + local PNG assets
- **Future 3D pipeline:** Blender and Three.js
- **Future 2D pipeline:** Rive and compatible open animation tools
- **Future video processing:** FFmpeg for silent animation-video export
- **Future cloud persistence:** PostgreSQL and object storage
- **AI integrations:** modular provider adapters

## Run the backend

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements-dev.txt
uvicorn app.main:app --app-dir backend --reload
```

Set provider credentials in the backend environment before using AI endpoints. Never commit real keys.

Run backend tests:

```bash
PYTHONPATH=backend pytest backend/tests
```

## Run the mobile app

```bash
cd mobile
npm install
npx expo start
```

For a physical Android phone, set `EXPO_PUBLIC_API_URL` to your computer's LAN IP and backend port. For the Android emulator, the usual host address is `http://10.0.2.2:8000`.

## Current limitations

Character memory, text storyboard generation and the character reference-image integration are implemented in code. The image provider has not yet been exercised with a real API key, and the Android app has not yet been built and tested on a device. Reference sheets are still 2D image assets; Production 2D/3D character rigging, editing and final-quality animation are future milestones. Voice, music and sound effects are intentionally created in external apps and combined with the exported silent animation video in CapCut. Anime 2.5 does not generate, import or mix audio. The mobile render controls and backend render-job flow have not yet been exercised on a physical Android device or a Blender-enabled host. The Blender script and background render-job API are implemented. A Blender executable still must be installed on the backend render machine; no hosted worker is provisioned and the Android app does not yet expose render-job controls.

## License

Not selected yet.
