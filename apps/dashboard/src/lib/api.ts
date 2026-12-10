export interface ToolAvailability {
  ffmpeg: boolean;
  ffprobe: boolean;
  node: boolean;
  npm: boolean;
}

export interface DatabaseHealth {
  status: string;
  table_count: number;
  tables: string[];
}

export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  environment: string;
  database: DatabaseHealth;
  tools: ToolAvailability;
  timestamp: string;
}

export interface DashboardStats {
  total_ideas: number;
  selected_ideas: number;
  production_jobs: number;
  jobs_rendering: number;
  qc_failures: number;
  assets_waiting_review: number;
  approved_assets: number;
  ready_to_upload_assets: number;
}

export interface ActivityLogItem {
  id: string;
  entity_type: string;
  entity_id: string | null;
  action: string;
  summary: string;
  details: Record<string, unknown> | null;
  actor: string;
  created_at: string;
}

export interface DashboardOverviewResponse {
  stats: DashboardStats;
  recent_activities: ActivityLogItem[];
  generated_at: string;
}

export interface IdeaItem {
  id: string;
  title: string;
  category: string;
  niche: string;
  description: string | null;
  visual_references: string[];
  keywords: string[];
  research_notes: string | null;
  status: string;
  priority: "low" | "medium" | "high";
  selected: boolean;
  selection_notes: string | null;
  brief_count: number;
  created_at: string;
  updated_at: string;
}

export interface IdeaListResponse {
  items: IdeaItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface ResearchReportItem {
  id: string;
  idea_id: string | null;
  method: string;
  provider: string | null;
  niche_suggestions: string[];
  motion_concepts: string[];
  suggested_keywords: string[];
  competition_observations: string | null;
  commercial_use_cases: string[];
  sources: string[];
  disclaimer: string;
  researched_at: string | null;
  created_at: string;
}

export interface ProviderStatusResponse {
  provider_name: string;
  ai_configured: boolean;
  mode_description: string;
}

export interface CreativeBriefItem {
  id: string;
  idea_id: string;
  idea_title: string | null;
  template_id: string | null;
  title: string;
  concept: string;
  visual_style: string;
  color_palette: string[];
  motion_type: string;
  duration_seconds: number;
  width: number;
  height: number;
  fps: number;
  aspect_ratio: string;
  loop_required: boolean;
  output_format: string;
  extra_params: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface CreativeBriefListResponse {
  items: CreativeBriefItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface TemplateItem {
  id: string;
  name: string;
  slug: string;
  category: string;
  engine: string;
  entry_path: string;
  description: string | null;
  default_params: Record<string, unknown>;
  parameter_schema: Record<string, unknown>;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ProductionJobItem {
  id: string;
  asset_id: string;
  asset_title: string | null;
  asset_version_id: string | null;
  version_number: number | null;
  rendered_path: string | null;
  template_id: string | null;
  template_name: string | null;
  engine: string;
  status: string;
  progress: number;
  parameters: Record<string, unknown>;
  retry_count: number;
  max_retries: number;
  log_path: string | null;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProductionJobListResponse {
  items: ProductionJobItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface JobLogResponse {
  job_id: string;
  log_path: string | null;
  content: string;
}

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    cache: "no-store",
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });
  if (!response.ok) {
    let detail = `Request failed (HTTP ${response.status})`;
    try {
      const errBody = (await response.json()) as { detail?: string | unknown };
      if (typeof errBody.detail === "string") {
        detail = errBody.detail;
      } else if (errBody.detail) {
        detail = JSON.stringify(errBody.detail);
      }
    } catch {
      // keep default detail
    }
    throw new Error(detail);
  }
  return (await response.json()) as T;
}

export function fetchHealth(): Promise<HealthResponse> {
  return apiFetch<HealthResponse>("/api/health");
}

export function fetchDashboardOverview(
  activityLimit = 15
): Promise<DashboardOverviewResponse> {
  return apiFetch<DashboardOverviewResponse>(
    `/api/dashboard/overview?activity_limit=${activityLimit}`
  );
}

// --- Phase 3: Research, Ideas, Briefs ---

export function fetchProviderStatus(): Promise<ProviderStatusResponse> {
  return apiFetch<ProviderStatusResponse>("/api/research/provider-status");
}

export function fetchResearchReports(limit = 20): Promise<ResearchReportItem[]> {
  return apiFetch<ResearchReportItem[]>(`/api/research/reports?limit=${limit}`);
}

export function runAIAssistResearch(payload: {
  topic: string;
  niche?: string;
  idea_id?: string;
  target_marketplaces?: string[];
  notes?: string;
}): Promise<ResearchReportItem> {
  return apiFetch<ResearchReportItem>("/api/research/ai-assist", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchIdeas(params?: {
  q?: string;
  status?: string;
  priority?: string;
  selected?: string;
  page?: number;
  page_size?: number;
}): Promise<IdeaListResponse> {
  const search = new URLSearchParams();
  if (params?.q) search.set("q", params.q);
  if (params?.status) search.set("status", params.status);
  if (params?.priority) search.set("priority", params.priority);
  if (params?.selected === "true" || params?.selected === "false") {
    search.set("selected", params.selected);
  }
  if (params?.page) search.set("page", String(params.page));
  if (params?.page_size) search.set("page_size", String(params.page_size));
  const qs = search.toString();
  return apiFetch<IdeaListResponse>(`/api/ideas${qs ? `?${qs}` : ""}`);
}

export function createIdea(payload: {
  title: string;
  category: string;
  niche: string;
  description?: string;
  visual_references: string[];
  keywords: string[];
  research_notes?: string;
  priority: "low" | "medium" | "high";
}): Promise<IdeaItem> {
  return apiFetch<IdeaItem>("/api/ideas", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateIdea(
  ideaId: string,
  payload: Partial<{
    status: string;
    priority: "low" | "medium" | "high";
    selected: boolean;
    selection_notes: string;
    research_notes: string;
  }>
): Promise<IdeaItem> {
  return apiFetch<IdeaItem>(`/api/ideas/${ideaId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function fetchBriefs(params?: {
  q?: string;
  idea_id?: string;
  page?: number;
  page_size?: number;
}): Promise<CreativeBriefListResponse> {
  const search = new URLSearchParams();
  if (params?.q) search.set("q", params.q);
  if (params?.idea_id) search.set("idea_id", params.idea_id);
  if (params?.page) search.set("page", String(params.page));
  if (params?.page_size) search.set("page_size", String(params.page_size));
  const qs = search.toString();
  return apiFetch<CreativeBriefListResponse>(`/api/briefs${qs ? `?${qs}` : ""}`);
}

export function createBrief(payload: {
  idea_id: string;
  title: string;
  concept: string;
  visual_style: string;
  color_palette: string[];
  motion_type: string;
  duration_seconds: number;
  width: number;
  height: number;
  fps: number;
  aspect_ratio: string;
  loop_required: boolean;
  output_format: string;
}): Promise<CreativeBriefItem> {
  return apiFetch<CreativeBriefItem>("/api/briefs", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

// --- Phase 4: Templates & Production Queue ---

export function fetchTemplates(activeOnly = false): Promise<TemplateItem[]> {
  return apiFetch<TemplateItem[]>(
    `/api/templates${activeOnly ? "?active_only=true" : ""}`
  );
}

export function fetchProductionJobs(params?: {
  status?: string;
  page?: number;
  page_size?: number;
}): Promise<ProductionJobListResponse> {
  const search = new URLSearchParams();
  if (params?.status) search.set("status", params.status);
  if (params?.page) search.set("page", String(params.page));
  if (params?.page_size) search.set("page_size", String(params.page_size));
  const qs = search.toString();
  return apiFetch<ProductionJobListResponse>(
    `/api/production/jobs${qs ? `?${qs}` : ""}`
  );
}

export function createProductionJob(payload: {
  brief_id: string;
  template_id: string;
  engine?: "remotion" | "python_procedural";
  width?: number;
  height?: number;
  fps?: number;
  duration_seconds?: number;
  colors?: string[];
  speed?: number;
  seed?: number;
  softness?: number;
  auto_start?: boolean;
}): Promise<ProductionJobItem> {
  return apiFetch<ProductionJobItem>("/api/production/jobs", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function cancelProductionJob(jobId: string): Promise<ProductionJobItem> {
  return apiFetch<ProductionJobItem>(`/api/production/jobs/${jobId}/cancel`, {
    method: "POST",
  });
}

export function retryProductionJob(jobId: string): Promise<ProductionJobItem> {
  return apiFetch<ProductionJobItem>(`/api/production/jobs/${jobId}/retry`, {
    method: "POST",
  });
}

export function fetchJobLogs(jobId: string): Promise<JobLogResponse> {
  return apiFetch<JobLogResponse>(`/api/production/jobs/${jobId}/logs`);
}
