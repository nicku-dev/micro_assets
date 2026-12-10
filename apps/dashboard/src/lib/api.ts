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

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

export async function fetchHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE_URL}/api/health`, {
    cache: "no-store",
  });
  if (!response.ok) {
    throw new Error(`Backend health check failed with status ${response.status}`);
  }
  return (await response.json()) as HealthResponse;
}

export async function fetchDashboardOverview(
  activityLimit = 15
): Promise<DashboardOverviewResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/dashboard/overview?activity_limit=${activityLimit}`,
    { cache: "no-store" }
  );
  if (!response.ok) {
    throw new Error(
      `Failed to load dashboard overview (HTTP ${response.status})`
    );
  }
  return (await response.json()) as DashboardOverviewResponse;
}
