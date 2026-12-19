import os
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.asset_schemas import CharacterVisualAsset
from app.asset_service import (
    AssetProviderError,
    AssetProviderNotConfigured,
    generate_character_reference,
)
from app.render_schemas import RenderManifestResponse
from app.render_manifest_service import build_render_manifest
from app.render_job_schemas import RenderJobResponse
from app.render_job_service import get_job_status, queue_render, render_video_path, run_render_job
from app.memory_schemas import (
    CharacterProfile,
    CharacterProfileCreate,
    ProjectSaveRequest,
    ProjectSaveResponse,
    StoryboardResponse,
)
from app.memory_store import (
    create_character,
    get_character,
    initialize_store,
    list_character_assets,
    list_characters,
    save_project,
    update_character,
)
from app.storyboard_service import build_storyboard
from app.schemas import StoryRequest, StoryResponse
from app.story_service import (
    StoryProviderError,
    StoryProviderNotConfigured,
    generate_story,
)

app = FastAPI(
    title="Anime AI API",
    description="Story planning, character memory, storyboard and visual asset API for Anime AI.",
    version="0.4.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict to deployed app origins before production.
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup() -> None:
    initialize_store()
    Path(os.getenv("ANIME_AI_ASSET_DIR", "anime_ai_assets")).mkdir(parents=True, exist_ok=True)


@app.get("/", tags=["system"])
async def root() -> dict[str, str]:
    return {"name": "Anime AI API", "status": "online", "docs": "/docs"}


@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/project/status", tags=["project"])
async def project_status() -> dict[str, object]:
    return {
        "project": "Anime AI",
        "version": "0.4.0",
        "stage": "blender-proxy-animatic",
        "capabilities": {
            "story_generation": "available_with_ai_provider",
            "character_memory": "available",
            "storyboard_builder": "available",
            "character_reference_images": "available_with_ai_provider",
            "two_d_generation": "planned",
            "three_d_generation": "proxy_animatic_renderer_requires_blender",
            "external_audio_integration": "planned_import_external_audio_for_final_video",
            "video_export": "background_render_jobs_requires_blender_worker",
        },
    }


@app.post("/api/v1/stories/generate", response_model=StoryResponse, tags=["stories"])
async def create_story(request: StoryRequest) -> StoryResponse:
    try:
        return await generate_story(request)
    except StoryProviderNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except StoryProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/v1/characters", response_model=CharacterProfile, status_code=201, tags=["characters"])
async def create_character_profile(request: CharacterProfileCreate) -> CharacterProfile:
    return CharacterProfile.model_validate(create_character(request.model_dump()))


@app.get("/api/v1/characters", response_model=list[CharacterProfile], tags=["characters"])
async def get_character_profiles() -> list[CharacterProfile]:
    return [CharacterProfile.model_validate(item) for item in list_characters()]


@app.get("/api/v1/characters/{character_id}", response_model=CharacterProfile, tags=["characters"])
async def read_character_profile(character_id: str) -> CharacterProfile:
    from app.memory_store import get_character

    profile = get_character(character_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Character profile not found.")
    return CharacterProfile.model_validate(profile)


@app.put("/api/v1/characters/{character_id}", response_model=CharacterProfile, tags=["characters"])
async def edit_character_profile(
    character_id: str, request: CharacterProfileCreate
) -> CharacterProfile:
    from app.memory_store import update_character

    profile = update_character(character_id, request.model_dump())
    if profile is None:
        raise HTTPException(status_code=404, detail="Character profile not found.")
    return CharacterProfile.model_validate(profile)


@app.post("/api/v1/projects", response_model=ProjectSaveResponse, status_code=201, tags=["projects"])
async def create_project(request: ProjectSaveRequest) -> ProjectSaveResponse:
    return ProjectSaveResponse.model_validate(save_project(request.model_dump()))


@app.post(
    "/api/v1/projects/{project_id}/storyboard",
    response_model=StoryboardResponse,
    tags=["storyboard"],
)
async def create_storyboard(project_id: str) -> StoryboardResponse:
    storyboard = build_storyboard(project_id)
    if storyboard is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return StoryboardResponse.model_validate(storyboard)


@app.post(
    "/api/v1/projects/{project_id}/render-manifest",
    response_model=RenderManifestResponse,
    tags=["rendering"],
)
async def create_render_manifest(project_id: str) -> RenderManifestResponse:
    manifest = build_render_manifest(project_id)
    if manifest is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return RenderManifestResponse.model_validate(manifest)


@app.post(
    "/api/v1/projects/{project_id}/render",
    response_model=RenderJobResponse,
    status_code=202,
    tags=["rendering"],
)
async def start_project_render(project_id: str, background_tasks: BackgroundTasks) -> RenderJobResponse:
    manifest = build_render_manifest(project_id)
    if manifest is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    job = queue_render(project_id, manifest)
    background_tasks.add_task(run_render_job, job["id"], job["manifest_path"], job["output_path"])
    return RenderJobResponse.model_validate(get_job_status(job["id"]))


@app.get("/api/v1/render-jobs/{job_id}", response_model=RenderJobResponse, tags=["rendering"])
async def read_render_job(job_id: str) -> RenderJobResponse:
    status = get_job_status(job_id)
    if status is None:
        raise HTTPException(status_code=404, detail="Render job not found.")
    return RenderJobResponse.model_validate(status)


@app.get("/api/v1/render-jobs/{job_id}/video", tags=["rendering"])
async def download_rendered_video(job_id: str) -> FileResponse:
    video_path = render_video_path(job_id)
    if video_path is None:
        raise HTTPException(status_code=404, detail="Rendered video is not ready.")
    return FileResponse(video_path, media_type="video/mp4", filename=f"anime-ai-{job_id}.mp4")


@app.put("/api/v1/characters/{character_id}/model", tags=["character-assets"])
async def upload_character_model(character_id: str, request: Request, format: str = "glb") -> dict[str, str]:
    """Upload an original rigged model as raw GLB, GLTF JSON, or FBX bytes."""
    from app.memory_store import get_character

    if get_character(character_id) is None:
        raise HTTPException(status_code=404, detail="Character profile not found.")
    suffix = format.lower().lstrip(".")
    if suffix not in {"glb", "gltf", "fbx"}:
        raise HTTPException(status_code=415, detail="Supported model formats are GLB, GLTF and FBX.")
    max_bytes = 100 * 1024 * 1024
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > max_bytes:
        raise HTTPException(status_code=413, detail="Model file exceeds the 100 MB upload limit.")
    chunks = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(status_code=413, detail="Model file exceeds the 100 MB upload limit.")
        chunks.append(chunk)
    payload = b"".join(chunks)
    valid = (
        (suffix == "glb" and payload.startswith(b"glTF"))
        or (suffix == "gltf" and payload.lstrip().startswith((b"{", b"[")))
        or (suffix == "fbx" and (payload.startswith(b"Kaydara FBX Binary") or payload.lstrip().startswith(b"; FBX")))
    )
    if not valid:
        raise HTTPException(status_code=400, detail="The uploaded file does not match the selected 3D model format.")
    model_dir = Path(os.getenv("ANIME_AI_MODEL_DIR", "anime_ai_models"))
    model_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{character_id}.{suffix}"
    destination = model_dir / filename
    temporary = destination.with_suffix(destination.suffix + ".uploading")
    temporary.write_bytes(payload)
    temporary.replace(destination)
    return {"character_id": character_id, "model_asset": filename, "format": suffix, "uploaded": "true"}

@app.post(
    "/api/v1/characters/{character_id}/reference-image",
    response_model=CharacterVisualAsset,
    status_code=201,
    tags=["character-assets"],
)
async def create_character_reference_image(character_id: str) -> CharacterVisualAsset:
    from app.memory_store import get_character

    character = get_character(character_id)
    if character is None:
        raise HTTPException(status_code=404, detail="Character profile not found.")
    try:
        asset = await generate_character_reference(character)
        return CharacterVisualAsset.model_validate(asset)
    except AssetProviderNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except AssetProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/v1/characters/{character_id}/assets", tags=["character-assets"])
async def get_character_reference_assets(character_id: str) -> list[dict[str, object]]:
    from app.memory_store import get_character

    if get_character(character_id) is None:
        raise HTTPException(status_code=404, detail="Character profile not found.")
    return [
        {
            "asset_id": item["id"],
            "character_id": item["character_id"],
            "image_url": f"/assets/{item['filename']}",
            "prompt": item["prompt"],
            "created_at": item["created_at"],
        }
        for item in list_character_assets(character_id)
    ]


@app.get("/assets/{filename}", include_in_schema=False)
async def read_generated_asset(filename: str) -> FileResponse:
    if Path(filename).name != filename or not filename.endswith(".png"):
        raise HTTPException(status_code=404, detail="Asset not found.")
    asset_path = Path(os.getenv("ANIME_AI_ASSET_DIR", "anime_ai_assets")) / filename
    if not asset_path.is_file():
        raise HTTPException(status_code=404, detail="Asset not found.")
    return FileResponse(asset_path, media_type="image/png")
