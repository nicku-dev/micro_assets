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

export interface QCReportItem {
  id: string;
  asset_version_id: string;
  production_job_id: string | null;
  technical_status: string;
  visual_status: string;
  file_exists: boolean;
  file_readable: boolean;
  duration_seconds: number | null;
  width: number | null;
  height: number | null;
  fps: number | null;
  codec: string | null;
  container_format: string | null;
  file_size_bytes: number | null;
  has_audio_stream: boolean | null;
  preview_generated: boolean;
  checks_detail: Record<string, unknown>;
  warnings: string[];
  errors: string[];
  checked_at: string | null;
  created_at: string;
}

export interface MetadataItem {
  id: string;
  asset_version_id: string;
  status: string;
  title: string;
  description: string | null;
  keywords: string[];
  marketplace_metadata: Record<string, Record<string, unknown>>;
  technical_properties: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface ReviewQueueItem {
  asset_id: string;
  asset_title: string;
  asset_slug: string;
  version_id: string;
  version_number: number;
  version_state: string;
  thumbnail_url: string | null;
  preview_url: string | null;
  production_date: string;
  duration_seconds: number | null;
  width: number | null;
  height: number | null;
  fps: number | null;
  codec: string | null;
  technical_qc_status: string;
  visual_qc_status: string;
  metadata_status: string;
  latest_review_decision: string | null;
  latest_review_notes: string | null;
}

export interface ReviewQueueResponse {
  items: ReviewQueueItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface ReviewRecordItem {
  id: string;
  asset_version_id: string;
  qc_report_id: string | null;
  decision: string;
  notes: string | null;
  reviewer: string;
  reviewed_at: string | null;
  created_at: string;
}

export interface VersionHistoryItem {
  version_id: string;
  version_number: number;
  state: string;
  created_at: string;
  rendered_path: string | null;
  rendered_url: string | null;
  preview_url: string | null;
  approved_path: string | null;
  approved_url: string | null;
  thumbnail_url: string | null;
  technical_qc_status: string;
  visual_qc_status: string;
  metadata_status: string;
  metadata_updated_at: string | null;
  reviews: ReviewRecordItem[];
}

export interface CreativeBriefSummary {
  id: string;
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
}

export interface ReviewDetailResponse {
  asset_id: string;
  asset_title: string;
  asset_slug: string;
  asset_category: string;
  asset_state: string;
  version_id: string;
  version_number: number;
  version_state: string;
  version_created_at: string;
  render_params: Record<string, unknown>;
  preview_url: string | null;
  rendered_url: string | null;
  approved_url: string | null;
  thumbnail_url: string | null;
  rendered_path: string | null;
  approved_path: string | null;
  brief: CreativeBriefSummary | null;
  qc_report: QCReportItem | null;
  metadata: MetadataItem | null;
  metadata_validation_issues: string[];
  can_approve: boolean;
  approval_block_reasons: string[];
  reviews: ReviewRecordItem[];
  version_history: VersionHistoryItem[];
}

export interface ReviewActionResponse {
  review: ReviewRecordItem;
  asset_id: string;
  asset_version_id: string;
  new_state: string;
  approved_path: string | null;
}

// --- Phase 7: Marketplace Operations & Performance Types ---

export type MarketplaceCode = "ADOBE_STOCK" | "POND5";
export type RejectionCategory =
  | "TECHNICAL_QUALITY"
  | "VISUAL_QUALITY"
  | "COPYRIGHT_OR_RELEASE"
  | "METADATA_OR_KEYWORDS"
  | "COMMERCIAL_OR_CONTENT_POLICY"
  | "OTHER";

export interface ApprovedVersionOption {
  asset_id: string;
  asset_title: string;
  asset_category: string;
  version_id: string;
  version_number: number;
  state: string;
  thumbnail_url: string | null;
  existing_marketplaces: string[];
}

export interface SubmissionItem {
  id: string;
  asset_id: string | null;
  asset_title: string;
  asset_category: string;
  asset_version_id: string;
  version_number: number;
  version_state: string;
  thumbnail_url: string | null;
  preview_url: string | null;
  marketplace: string;
  submission_status: string;
  marketplace_item_id: string | null;
  submission_date: string | null;
  review_date: string | null;
  acceptance_date: string | null;
  decision_at: string | null;
  rejection_reason: string | null;
  rejection_category: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface SubmissionListResponse {
  items: SubmissionItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface PerformanceRecordItem {
  id: string;
  submission_id: string | null;
  asset_id: string | null;
  asset_title: string;
  asset_version_id: string | null;
  version_number: number | null;
  marketplace: string;
  reporting_period: string;
  downloads: number;
  revenue: string;
  currency: string;
  source: string;
  notes: string | null;
  recorded_at: string;
  created_at: string;
  updated_at: string;
}

export interface PerformanceListResponse {
  items: PerformanceRecordItem[];
  total: number;
  data_source: string;
  data_disclaimer: string;
}

export interface SubmissionHistoryEvent {
  id: string;
  action: string;
  summary: string;
  actor: string;
  created_at: string;
}

export interface SubmissionDetailResponse {
  submission: SubmissionItem;
  approval_reviewer: string | null;
  approval_date: string | null;
  approval_notes: string | null;
  status_history: SubmissionHistoryEvent[];
  performance_history: PerformanceRecordItem[];
  data_source: string;
  data_disclaimer: string;
}

export interface PeriodTrendPoint {
  reporting_period: string;
  downloads: number;
  revenue_by_currency: Record<string, string>;
}

export interface TopAssetPerformance {
  asset_id: string;
  asset_title: string;
  asset_category: string;
  downloads: number;
  revenue_by_currency: Record<string, string>;
}

export interface MarketplaceAnalyticsOverview {
  total_submissions: number;
  ready_submissions: number;
  submitted_submissions: number;
  in_review_submissions: number;
  accepted_submissions: number;
  rejected_submissions: number;
  withdrawn_submissions: number;
  acceptance_rate_percent: number | null;
  rejection_rate_percent: number | null;
  total_downloads: number;
  revenue_by_currency: Record<string, string>;
  trends_by_period: PeriodTrendPoint[];
  top_assets: TopAssetPerformance[];
  data_source: string;
  data_disclaimer: string;
}

export interface MarketplaceComparisonItem {
  marketplace: string;
  total_submissions: number;
  in_review_submissions: number;
  accepted_submissions: number;
  rejected_submissions: number;
  acceptance_rate_percent: number | null;
  rejection_rate_percent: number | null;
  total_downloads: number;
  revenue_by_currency: Record<string, string>;
}

export interface MarketplaceComparisonResponse {
  items: MarketplaceComparisonItem[];
  data_source: string;
  data_disclaimer: string;
}

export interface CategoryPerformanceItem {
  category: string;
  submissions: number;
  accepted_submissions: number;
  downloads: number;
  revenue_by_currency: Record<string, string>;
}

export interface CategoryPerformanceResponse {
  items: CategoryPerformanceItem[];
  data_source: string;
  data_disclaimer: string;
}

export interface RejectionCategoryCount {
  category: string;
  count: number;
  percentage: number;
}

export interface RejectionAnalyticsResponse {
  total_rejections: number;
  by_category: RejectionCategoryCount[];
  by_marketplace: Record<string, number>;
  data_source: string;
  data_disclaimer: string;
}

export interface AssetLibraryItem {
  id: string;
  title: string;
  slug: string;
  category: string;
  state: string;
  current_version_number: number;
  version_count: number;
  latest_version_id: string | null;
  latest_version_state: string | null;
  thumbnail_url: string | null;
  preview_url: string | null;
  approved_url: string | null;
  technical_qc_status: string;
  metadata_status: string;
  can_export: boolean;
  created_at: string;
  updated_at: string;
}

export interface AssetLibraryResponse {
  items: AssetLibraryItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface ExportPackageResponse {
  asset_id: string;
  asset_version_id: string;
  export_path: string;
  download_url: string;
  size_bytes: number;
  included_files: string[];
}

export interface TemplateFieldSchema {
  key: string;
  label: string;
  type:
    | "text"
    | "number"
    | "slider"
    | "color"
    | "color_palette"
    | "select"
    | "toggle"
    | "checkbox"
    | "range"
    | "seed"
    | "duration"
    | "resolution"
    | "fps";
  description?: string;
  default?: unknown;
  min?: number;
  max?: number;
  step?: number;
  options?: Array<string | number | { label: string; value: string | number }>;
  required?: boolean;
  group?: string;
  advanced?: boolean;
}

export interface TemplateValidateResponse {
  valid: boolean;
  errors: string[];
  warnings: string[];
  normalized_config: Record<string, unknown>;
  estimated_output: {
    width: number;
    height: number;
    fps: number;
    duration_seconds: number;
    total_frames: number;
    codec: string;
    pixel_format: string;
    container: string;
  };
}

export interface TemplatePresetItem {
  id: string;
  template_id: string;
  name: string;
  description: string | null;
  config: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface TemplatePreviewResponse {
  template_id: string;
  composition_id: string;
  preview_url: string;
  frame: number;
  estimated_output: Record<string, unknown>;
}

export interface BackupInfo {
  filename: string;
  relative_path: string;
  size_bytes: number;
  created_at: string;
  integrity?: string | null;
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

export function fetchTemplates(params?: {
  q?: string;
  category?: string;
  active_only?: boolean;
}): Promise<TemplateItem[]> {
  const search = new URLSearchParams();
  if (params?.q) search.set("q", params.q);
  if (params?.category) search.set("category", params.category);
  if (params?.active_only) search.set("active_only", "true");
  const qs = search.toString();
  return apiFetch<TemplateItem[]>(`/api/templates${qs ? `?${qs}` : ""}`);
}

export function fetchTrustedCompositions(): Promise<{
  compositions: Record<string, string>;
}> {
  return apiFetch("/api/templates/trusted-compositions");
}

export function registerTemplate(payload: {
  name: string;
  slug: string;
  category: string;
  engine: "remotion" | "python_procedural";
  entry_path: string;
  description?: string;
  default_params?: Record<string, unknown>;
  parameter_schema?: Record<string, unknown>;
}): Promise<TemplateItem> {
  return apiFetch<TemplateItem>("/api/templates", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function validateTemplateConfig(
  templateId: string,
  config: Record<string, unknown>
): Promise<TemplateValidateResponse> {
  return apiFetch<TemplateValidateResponse>(`/api/templates/${templateId}/validate`, {
    method: "POST",
    body: JSON.stringify({ config }),
  });
}

export function fetchTemplatePresets(
  templateId: string
): Promise<TemplatePresetItem[]> {
  return apiFetch<TemplatePresetItem[]>(`/api/templates/${templateId}/presets`);
}

export function saveTemplatePreset(
  templateId: string,
  payload: {
    name: string;
    description?: string;
    config: Record<string, unknown>;
  }
): Promise<TemplatePresetItem> {
  return apiFetch<TemplatePresetItem>(`/api/templates/${templateId}/presets`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function deleteTemplatePreset(
  templateId: string,
  presetId: string
): Promise<{ id: string; status: string }> {
  return apiFetch(`/api/templates/${templateId}/presets/${presetId}`, {
    method: "DELETE",
  });
}

export function generateTemplatePreview(
  templateId: string,
  payload: { config: Record<string, unknown>; frame?: number }
): Promise<TemplatePreviewResponse> {
  return apiFetch<TemplatePreviewResponse>(`/api/templates/${templateId}/preview`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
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
  template_params?: Record<string, unknown>;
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

// --- Phase 5 & 6: QC, Metadata Studio, Review Center ---

export function resolveMediaUrl(relativeUrl: string | null): string | null {
  if (!relativeUrl) return null;
  if (relativeUrl.startsWith("http://") || relativeUrl.startsWith("https://")) {
    return relativeUrl;
  }
  return `${API_BASE_URL}${relativeUrl}`;
}

export function fetchReviewQueue(params?: {
  q?: string;
  status?: string;
  qc_status?: string;
  sort?: string;
  page?: number;
  page_size?: number;
}): Promise<ReviewQueueResponse> {
  const search = new URLSearchParams();
  if (params?.q) search.set("q", params.q);
  if (params?.status) search.set("status", params.status);
  if (params?.qc_status) search.set("qc_status", params.qc_status);
  if (params?.sort) search.set("sort", params.sort);
  if (params?.page) search.set("page", String(params.page));
  if (params?.page_size) search.set("page_size", String(params.page_size));
  const qs = search.toString();
  return apiFetch<ReviewQueueResponse>(`/api/reviews/queue${qs ? `?${qs}` : ""}`);
}

export function fetchReviewDetail(versionId: string): Promise<ReviewDetailResponse> {
  return apiFetch<ReviewDetailResponse>(`/api/reviews/versions/${versionId}`);
}

export function runVersionQC(versionId: string): Promise<QCReportItem> {
  return apiFetch<QCReportItem>(`/api/qc/versions/${versionId}/run`, {
    method: "POST",
  });
}

export function updateVersionMetadata(
  versionId: string,
  payload: Partial<{
    title: string;
    description: string;
    keywords: string[];
    marketplace_metadata: Record<string, unknown>;
    status: "draft" | "reviewed" | "finalized";
  }>
): Promise<MetadataItem> {
  return apiFetch<MetadataItem>(`/api/metadata/versions/${versionId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function approveVersion(
  versionId: string,
  payload: {
    notes?: string;
    visual_qc_status?: "not_checked" | "passed" | "failed";
  }
): Promise<ReviewActionResponse> {
  return apiFetch<ReviewActionResponse>(`/api/reviews/versions/${versionId}/approve`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function rejectVersion(
  versionId: string,
  payload: {
    reason: string;
    visual_qc_status?: "not_checked" | "passed" | "failed";
  }
): Promise<ReviewActionResponse> {
  return apiFetch<ReviewActionResponse>(`/api/reviews/versions/${versionId}/reject`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function requestRevision(
  versionId: string,
  payload: {
    notes: string;
    visual_qc_status?: "not_checked" | "passed" | "failed";
  }
): Promise<ReviewActionResponse> {
  return apiFetch<ReviewActionResponse>(
    `/api/reviews/versions/${versionId}/request-revision`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

export function markVersionReadyToUpload(
  versionId: string
): Promise<{ asset_id: string; asset_version_id: string; new_state: string }> {
  return apiFetch(`/api/reviews/versions/${versionId}/ready-to-upload`, {
    method: "POST",
  });
}

// --- Phase 7: Marketplace Operations APIs ---

export function fetchApprovedVersions(): Promise<ApprovedVersionOption[]> {
  return apiFetch<ApprovedVersionOption[]>("/api/marketplace/approved-versions");
}

export function fetchMarketplaceSubmissions(params?: {
  q?: string;
  marketplace?: string;
  status?: string;
  sort?: string;
  page?: number;
  page_size?: number;
}): Promise<SubmissionListResponse> {
  const search = new URLSearchParams();
  if (params?.q) search.set("q", params.q);
  if (params?.marketplace) search.set("marketplace", params.marketplace);
  if (params?.status) search.set("status", params.status);
  if (params?.sort) search.set("sort", params.sort);
  if (params?.page) search.set("page", String(params.page));
  if (params?.page_size) search.set("page_size", String(params.page_size));
  const qs = search.toString();
  return apiFetch<SubmissionListResponse>(
    `/api/marketplace/submissions${qs ? `?${qs}` : ""}`
  );
}

export function createMarketplaceSubmission(payload: {
  asset_version_id: string;
  marketplace: MarketplaceCode;
  marketplace_item_id?: string;
  notes?: string;
}): Promise<SubmissionItem> {
  return apiFetch<SubmissionItem>("/api/marketplace/submissions", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchSubmissionDetail(
  submissionId: string
): Promise<SubmissionDetailResponse> {
  return apiFetch<SubmissionDetailResponse>(
    `/api/marketplace/submissions/${submissionId}`
  );
}

export function updateMarketplaceSubmission(
  submissionId: string,
  payload: Partial<{
    submission_status: string;
    marketplace_item_id: string;
    rejection_category: RejectionCategory;
    notes: string;
  }>
): Promise<SubmissionItem> {
  return apiFetch<SubmissionItem>(`/api/marketplace/submissions/${submissionId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function submitMarketplaceSubmission(
  submissionId: string,
  payload: { marketplace_item_id?: string; notes?: string }
): Promise<SubmissionItem> {
  return apiFetch<SubmissionItem>(
    `/api/marketplace/submissions/${submissionId}/submit`,
    { method: "POST", body: JSON.stringify(payload) }
  );
}

export function acceptMarketplaceSubmission(
  submissionId: string,
  payload: { marketplace_item_id?: string; notes?: string }
): Promise<SubmissionItem> {
  return apiFetch<SubmissionItem>(
    `/api/marketplace/submissions/${submissionId}/accept`,
    { method: "POST", body: JSON.stringify(payload) }
  );
}

export function rejectMarketplaceSubmission(
  submissionId: string,
  payload: {
    rejection_reason: string;
    rejection_category: RejectionCategory;
    notes?: string;
  }
): Promise<SubmissionItem> {
  return apiFetch<SubmissionItem>(
    `/api/marketplace/submissions/${submissionId}/reject`,
    { method: "POST", body: JSON.stringify(payload) }
  );
}

export function fetchPerformanceRecords(params?: {
  marketplace?: string;
  reporting_period?: string;
  submission_id?: string;
}): Promise<PerformanceListResponse> {
  const search = new URLSearchParams();
  if (params?.marketplace) search.set("marketplace", params.marketplace);
  if (params?.reporting_period) search.set("reporting_period", params.reporting_period);
  if (params?.submission_id) search.set("submission_id", params.submission_id);
  const qs = search.toString();
  return apiFetch<PerformanceListResponse>(
    `/api/marketplace/performance${qs ? `?${qs}` : ""}`
  );
}

export function createPerformanceRecord(payload: {
  submission_id: string;
  reporting_period: string;
  downloads: number;
  revenue: string;
  currency: string;
  notes?: string;
}): Promise<PerformanceRecordItem> {
  return apiFetch<PerformanceRecordItem>("/api/marketplace/performance", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updatePerformanceRecord(
  recordId: string,
  payload: Partial<{
    downloads: number;
    revenue: string;
    currency: string;
    notes: string;
  }>
): Promise<PerformanceRecordItem> {
  return apiFetch<PerformanceRecordItem>(`/api/marketplace/performance/${recordId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function deletePerformanceRecord(
  recordId: string
): Promise<{ id: string; status: string }> {
  return apiFetch(`/api/marketplace/performance/${recordId}`, {
    method: "DELETE",
  });
}

export function fetchMarketplaceAnalyticsOverview(): Promise<MarketplaceAnalyticsOverview> {
  return apiFetch<MarketplaceAnalyticsOverview>("/api/marketplace/analytics/overview");
}

export function fetchMarketplaceComparison(): Promise<MarketplaceComparisonResponse> {
  return apiFetch<MarketplaceComparisonResponse>("/api/marketplace/analytics/marketplaces");
}

export function fetchCategoryAnalytics(): Promise<CategoryPerformanceResponse> {
  return apiFetch<CategoryPerformanceResponse>("/api/marketplace/analytics/categories");
}

export function fetchRejectionAnalytics(): Promise<RejectionAnalyticsResponse> {
  return apiFetch<RejectionAnalyticsResponse>("/api/marketplace/analytics/rejections");
}

// --- Phase 8: Asset Library & System Backups ---

export function fetchAssets(params?: {
  q?: string;
  state?: string;
  page?: number;
  page_size?: number;
}): Promise<AssetLibraryResponse> {
  const search = new URLSearchParams();
  if (params?.q) search.set("q", params.q);
  if (params?.state) search.set("state", params.state);
  if (params?.page) search.set("page", String(params.page));
  if (params?.page_size) search.set("page_size", String(params.page_size));
  const qs = search.toString();
  return apiFetch<AssetLibraryResponse>(`/api/assets${qs ? `?${qs}` : ""}`);
}

export function exportVersionPackage(
  versionId: string
): Promise<ExportPackageResponse> {
  return apiFetch<ExportPackageResponse>(`/api/assets/versions/${versionId}/export`, {
    method: "POST",
  });
}

export function fetchDatabaseBackups(): Promise<BackupInfo[]> {
  return apiFetch<BackupInfo[]>("/api/system/backups");
}

export function createDatabaseBackup(): Promise<BackupInfo> {
  return apiFetch<BackupInfo>("/api/system/backup", { method: "POST" });
}
