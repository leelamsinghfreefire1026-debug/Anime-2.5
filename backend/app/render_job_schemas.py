from pydantic import BaseModel


class RenderJobResponse(BaseModel):
    job_id: str
    project_id: str
    status: str
    error: str | None = None
    video_url: str | None = None
    created_at: str
    updated_at: str
