import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from app.memory_store import (
    create_render_job,
    get_render_job,
    set_render_job_output,
    update_render_job,
)


def queue_render(project_id: str, manifest: dict[str, Any]) -> dict[str, Any]:
    render_dir = Path(os.getenv("ANIME_AI_RENDER_DIR", "anime_ai_renders")).resolve()
    render_dir.mkdir(parents=True, exist_ok=True)
    job = create_render_job(project_id, str(render_dir / "pending.mp4"))
    manifest_path = render_dir / f"{job['id']}.json"
    output_path = render_dir / f"{job['id']}.mp4"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    set_render_job_output(job["id"], str(output_path))
    return {**job, "output_path": str(output_path), "manifest_path": str(manifest_path)}


def run_render_job(job_id: str, manifest_path: str, output_path: str) -> None:
    if get_render_job(job_id) is None:
        return
    update_render_job(job_id, "running")
    try:
        manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
        renderer = manifest.get("renderer", "blender")
        if renderer == "2d_cutout":
            script = Path(__file__).resolve().parents[1] / "rendering" / "render_2d.py"
            command = [sys.executable, str(script), manifest_path, output_path]
            failure_message = "2D render failed."
        elif renderer == "blender":
            blender = os.getenv("BLENDER_EXECUTABLE", "blender")
            executable = shutil.which(blender) if os.path.sep not in blender else blender
            if not executable or not Path(executable).is_file():
                update_render_job(job_id, "failed", "Blender executable was not found. Configure BLENDER_EXECUTABLE on the render worker.")
                return
            script = Path(__file__).resolve().parents[1] / "rendering" / "blender_animatic.py"
            command = [executable, "-b", "--python", str(script), "--", manifest_path, output_path]
            failure_message = "Blender render failed."
        else:
            update_render_job(job_id, "failed", f"Unsupported renderer: {renderer}")
            return
        result = subprocess.run(command, capture_output=True, text=True, timeout=7200, check=False)
        if result.returncode != 0:
            update_render_job(job_id, "failed", (result.stderr or result.stdout or failure_message)[-2000:])
            return
        if not Path(output_path).is_file():
            update_render_job(job_id, "failed", f"{renderer} finished without creating the expected MP4.")
            return
        update_render_job(job_id, "completed")
    except subprocess.TimeoutExpired:
        update_render_job(job_id, "failed", "Render exceeded the two-hour worker limit.")
    except OSError as exc:
        update_render_job(job_id, "failed", str(exc))
    finally:
        Path(manifest_path).unlink(missing_ok=True)


def get_job_status(job_id: str) -> dict[str, Any] | None:
    job = get_render_job(job_id)
    if job is None:
        return None
    video_ready = job["status"] == "completed" and Path(job["output_path"]).is_file()
    return {
        "job_id": job["id"],
        "project_id": job["project_id"],
        "status": job["status"],
        "error": job["error"] or None,
        "video_url": f"/api/v1/render-jobs/{job['id']}/video" if video_ready else None,
        "created_at": job["created_at"],
        "updated_at": job["updated_at"],
    }


def render_video_path(job_id: str) -> Path | None:
    job = get_render_job(job_id)
    if not job or job["status"] != "completed":
        return None
    path = Path(job["output_path"]).resolve()
    allowed_root = Path(os.getenv("ANIME_AI_RENDER_DIR", "anime_ai_renders")).resolve()
    if path.parent != allowed_root or not path.is_file():
        return None
    return path
