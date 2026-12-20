export type StoryRequest = {
  idea: string;
  animation_style: "2D" | "3D";
  tone: string;
  duration_seconds: number;
};

export type Story = {
  title: string;
  logline: string;
  animation_style: "2D" | "3D";
  duration_seconds: number;
  characters: Array<{
    name: string;
    role: string;
    appearance: string;
    personality: string;
  }>;
  scenes: Array<{
    number: number;
    title: string;
    location: string;
    action: string;
    dialogue: string;
    visual_prompt: string;
  }>;
};

export type SavedProject = {
  project_id: string;
  title: string;
  character_ids: string[];
  saved: boolean;
};

export type CharacterVisualAsset = {
  asset_id: string;
  character_id: string;
  image_url: string;
  prompt: string;
  created_at: string;
};

export type Storyboard = {
  project_id: string;
  shots: Array<{
    shot_number: number;
    scene_number: number;
    shot_type: "establishing" | "medium" | "close_up";
    camera_direction: string;
    visual_prompt: string;
    animation_action: "idle" | "look" | "gesture" | "walk" | "run" | "jump" | "celebrate";
    motion_intensity: "subtle" | "moderate" | "energetic";
    dialogue: string;
  }>;
};

const API_BASE_URL = process.env.EXPO_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

async function readError(response: Response): Promise<string> {
  try {
    const payload = await response.json();
    return typeof payload.detail === "string" ? payload.detail : "The request failed.";
  } catch {
    return `Anime AI API returned HTTP ${response.status}`;
  }
}

async function postJson<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
  });
  if (!response.ok) throw new Error(await readError(response));
  return (await response.json()) as T;
}

export async function generateStory(request: StoryRequest): Promise<Story> {
  return postJson<Story>("/api/v1/stories/generate", request);
}

export async function saveProject(story: Story): Promise<SavedProject> {
  return postJson<SavedProject>("/api/v1/projects", story);
}

export async function generateCharacterReference(characterId: string): Promise<CharacterVisualAsset> {
  const asset = await postJson<CharacterVisualAsset>(
    `/api/v1/characters/${characterId}/reference-image`,
  );
  return { ...asset, image_url: `${API_BASE_URL}${asset.image_url}` };
}

export async function generateStoryboard(projectId: string): Promise<Storyboard> {
  return postJson<Storyboard>(`/api/v1/projects/${projectId}/storyboard`);
}


export type RenderManifest = {
  project_id: string;
  title: string;
  animation_style: "2D" | "3D";
  renderer: string;
  status: string;
  fps: number;
  resolution: { width: number; height: number };
  total_frames: number;
  episode_duration_seconds: number;
  shots: Array<{
    shot_number: number;
    scene_number: number;
    shot_type: string;
    start_frame: number;
    end_frame: number;
    duration_frames: number;
    camera_preset: string;
    camera_direction: string;
    visual_prompt: string;
    animation_action: "idle" | "look" | "gesture" | "walk" | "run" | "jump" | "celebrate";
    motion_intensity: "subtle" | "moderate" | "energetic";
    dialogue: string;
  }>;
  notes: string[];
};

export type RenderJob = {
  job_id: string;
  project_id: string;
  status: "queued" | "running" | "completed" | "failed";
  error?: string | null;
  video_url?: string | null;
  created_at: string;
  updated_at: string;
};

export async function createRenderManifest(projectId: string): Promise<RenderManifest> {
  return postJson<RenderManifest>(`/api/v1/projects/${projectId}/render-manifest`);
}

export async function startRender(projectId: string): Promise<RenderJob> {
  return postJson<RenderJob>(`/api/v1/projects/${projectId}/render`);
}

export async function getRenderJob(jobId: string): Promise<RenderJob> {
  const response = await fetch(`${API_BASE_URL}/api/v1/render-jobs/${jobId}`);
  if (!response.ok) throw new Error(await readError(response));
  return (await response.json()) as RenderJob;
}

export function getRenderVideoUrl(job: RenderJob): string | null {
  return job.video_url ? `${API_BASE_URL}${job.video_url}` : null;
}


export type UploadedCharacterModel = {
  character_id: string;
  model_asset: string;
  format: "glb" | "gltf" | "fbx";
  uploaded: string;
};

export async function uploadCharacterModel(
  characterId: string,
  fileUri: string,
  filename: string,
): Promise<UploadedCharacterModel> {
  const match = filename.toLowerCase().match(/\.(glb|gltf|fbx)$/);
  if (!match) throw new Error("Choose a .glb, .gltf or .fbx model file.");
  const format = match[1] as UploadedCharacterModel["format"];
  const localFile = await fetch(fileUri);
  if (!localFile.ok) throw new Error("Could not read the selected model file.");
  const fileBlob = await localFile.blob();
  if (fileBlob.size > 100 * 1024 * 1024) {
    throw new Error("Model files must be 100 MB or smaller.");
  }
  const response = await fetch(
    `${API_BASE_URL}/api/v1/characters/${encodeURIComponent(characterId)}/model?format=${format}`,
    {
      method: "PUT",
      headers: { "Content-Type": "application/octet-stream" },
      body: fileBlob,
    },
  );
  if (!response.ok) throw new Error(await readError(response));
  return (await response.json()) as UploadedCharacterModel;
}
