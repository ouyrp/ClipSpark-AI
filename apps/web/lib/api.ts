const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";

export type Project = {
  id: string;
  name: string;
  status: string;
  created_at: string;
  updated_at: string;
};

export type Asset = {
  id: string;
  project_id: string;
  type: string;
  filename: string;
  original_url: string;
  duration_seconds: number | null;
  width: number | null;
  height: number | null;
  fps: number | null;
  created_at: string;
};

export type EditPlan = {
  id: string;
  project_id: string;
  asset_id: string;
  target_platform: string;
  aspect_ratio: string;
  duration_seconds: number | null;
  plan: Record<string, any>;
  status: string;
  created_at: string;
};

export type RenderJob = {
  id: string;
  project_id: string;
  edit_plan_id: string;
  status: string;
  progress: number;
  output_video_url: string | null;
  output_cover_url: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
};

export type AssetSource = {
  id: string;
  name: string;
  types: string[];
  license: string;
  commercial_allowed: boolean | string;
  attribution_required: boolean | string;
  integration_priority: number;
  url?: string;
  notes?: string;
};

export type TemplatePreset = {
  id: string;
  name: string;
  tone: string;
  platform: string;
  ratio: string;
  goal: string;
  tags: string[];
  industry?: string[];
  effect_bundle?: string[];
};

export type SourceSearchResult = {
  source: string;
  status: string;
  items: Array<Record<string, any>>;
  summary?: Record<string, any>;
  note?: string;
  error?: string;
};

export type Feedback = {
  id: string;
  project_id: string;
  edit_plan_id: string | null;
  action: string;
  style_variant: string | null;
  visual_style: string | null;
  effect_style: string | null;
  bgm_style: string | null;
  note: string | null;
  created_at: string;
};

export type HealthConfig = {
  status: string;
  default_ai_provider: string;
  providers: Record<string, boolean>;
  asr: Record<string, boolean>;
  asset_sources: Record<string, boolean>;
  storage_driver: string;
};

export type AiTestResult = {
  status: string;
  ok?: boolean;
  message?: string;
  ai_provider: string;
  ai_model?: string;
  error?: string;
  note?: string;
};

export type VisionTestResult = {
  status: string;
  ai_provider: string;
  ai_model?: string;
  summary?: string;
  recommended_tone?: string;
  error?: string;
  note?: string;
};

export type AsrTestResult = {
  status: string;
  provider?: string;
  model?: string;
  text?: string;
  segments?: number;
  audio_info?: Record<string, any>;
  error?: string;
  note?: string;
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: init?.body instanceof FormData ? init.headers : { "Content-Type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed: ${response.status}`);
  }
  return response.json();
}

export function createProject(name: string) {
  return request<Project>("/projects", {
    method: "POST",
    body: JSON.stringify({ name }),
  });
}

export function uploadAsset(projectId: string, file: File) {
  const formData = new FormData();
  formData.append("file", file);
  return request<Asset>(`/projects/${projectId}/assets`, {
    method: "POST",
    body: formData,
  });
}

export function importSourceAsset(
  projectId: string,
  payload: {
    download_url: string;
    filename?: string;
    source?: string;
    source_url?: string;
    license?: string;
    author?: string;
    asset_type?: string;
  },
) {
  return request<Asset>(`/projects/${projectId}/assets/import-source`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function importLocalMusic(projectId: string, payload: { local_path: string; filename?: string }) {
  return request<Asset>(`/projects/${projectId}/assets/import-local-music`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listProjects() {
  return request<Project[]>("/projects");
}

export function deleteProject(projectId: string) {
  return request<{ status: string; project_id: string }>(`/projects/${projectId}`, {
    method: "DELETE",
  });
}

export function listAssets(projectId: string) {
  return request<Asset[]>(`/projects/${projectId}/assets`);
}

export function deleteAsset(projectId: string, assetId: string) {
  return request<{ status: string; asset_id: string }>(`/projects/${projectId}/assets/${assetId}`, {
    method: "DELETE",
  });
}

export function listEditPlans(projectId: string) {
  return request<EditPlan[]>(`/projects/${projectId}/generate/plans`);
}

export function listRenderJobs(projectId?: string, editPlanId?: string) {
  const params = new URLSearchParams();
  if (projectId) params.set("project_id", projectId);
  if (editPlanId) params.set("edit_plan_id", editPlanId);
  const suffix = params.toString() ? `?${params.toString()}` : "";
  return request<RenderJob[]>(`/render-jobs${suffix}`);
}

export function getRenderJob(renderJobId: string) {
  return request<RenderJob>(`/render-jobs/${renderJobId}`);
}

export function listAssetSources() {
  return request<AssetSource[]>("/asset-sources");
}

export function listTemplatePresets() {
  return request<TemplatePreset[]>("/asset-sources/templates");
}

export function listLocalMusic(query = "", usableOnly = false, limit = 24) {
  const params = new URLSearchParams();
  if (query.trim()) params.set("q", query.trim());
  if (usableOnly) params.set("usable_only", "true");
  params.set("limit", String(limit));
  return request<SourceSearchResult>(`/asset-sources/local-music?${params.toString()}`);
}

export function getConfigStatus() {
  return request<HealthConfig>("/health/config");
}

export function testAiProvider(provider?: string) {
  const suffix = provider ? `?provider=${encodeURIComponent(provider)}` : "";
  return request<AiTestResult>(`/health/ai-test${suffix}`);
}

export function testVisionProvider(provider?: string) {
  const suffix = provider ? `?provider=${encodeURIComponent(provider)}` : "";
  return request<VisionTestResult>(`/health/vision-test${suffix}`);
}

export function testAsrProvider() {
  return request<AsrTestResult>("/health/asr-test");
}

export function searchAssetSources(query: string, kind = "videos", source = "pexels") {
  const params = new URLSearchParams({ q: query, source, kind });
  return request<SourceSearchResult>(`/asset-sources/search?${params.toString()}`);
}

export function createFeedback(editPlanId: string, action: string, note?: string) {
  return request<Feedback>(`/feedback/edit-plans/${editPlanId}`, {
    method: "POST",
    body: JSON.stringify({ action, note }),
  });
}

export function analyzeAsset(projectId: string, assetId: string, aiProvider?: string) {
  return request<Record<string, any>>(`/projects/${projectId}/assets/${assetId}/analyze`, {
    method: "POST",
    body: JSON.stringify({ ai_provider: aiProvider }),
  });
}

export function generatePlans(input: {
  projectId: string;
  assetId: string;
  assetIds?: string[];
  bgmAssetId?: string;
  targetPlatform: string;
  aspectRatio: string;
  versionCount: number;
  userGoal?: string;
  creativeTone: string;
  templateId?: string;
  aiProvider?: string;
}) {
  return request<EditPlan[]>(`/projects/${input.projectId}/generate`, {
    method: "POST",
    body: JSON.stringify({
      asset_id: input.assetId,
      asset_ids: input.assetIds,
      bgm_asset_id: input.bgmAssetId,
      target_platform: input.targetPlatform,
      aspect_ratio: input.aspectRatio,
      version_count: input.versionCount,
      user_goal: input.userGoal,
      creative_tone: input.creativeTone,
      template_id: input.templateId,
      ai_provider: input.aiProvider,
    }),
  });
}

export function generateFromText(input: {
  idea: string;
  projectName: string;
  targetPlatform: string;
  aspectRatio: string;
  versionCount: number;
  creativeTone: string;
  templateId?: string;
  aiProvider?: string;
}) {
  return request<EditPlan[]>("/text-generate", {
    method: "POST",
    body: JSON.stringify({
      idea: input.idea,
      project_name: input.projectName,
      target_platform: input.targetPlatform,
      aspect_ratio: input.aspectRatio,
      version_count: input.versionCount,
      creative_tone: input.creativeTone,
      template_id: input.templateId,
      ai_provider: input.aiProvider,
    }),
  });
}

export function updateEditPlan(
  editPlanId: string,
  payload: {
    title?: string;
    hook?: string;
    caption_lines?: string[];
    caption_segments?: Array<Record<string, any>>;
    visual_style?: string;
    effect_style?: string;
    bgm_style?: string;
    bgm_volume?: number;
  },
) {
  return request<EditPlan>(`/edit-plans/${editPlanId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function rerenderEditPlan(editPlanId: string) {
  return request<EditPlan>(`/edit-plans/${editPlanId}/render`, {
    method: "POST",
    body: JSON.stringify({}),
  });
}

export function rerenderEditPlanAsync(editPlanId: string) {
  return request<{ job_id: string; status: string; progress: number }>(`/edit-plans/${editPlanId}/render-async`, {
    method: "POST",
    body: JSON.stringify({}),
  });
}

export function editPlanDownloadUrl(editPlanId: string) {
  return `${API_BASE_URL}/edit-plans/${editPlanId}/download`;
}

export function editPlanCoverDownloadUrl(editPlanId: string) {
  return `${API_BASE_URL}/edit-plans/${editPlanId}/cover-download`;
}
