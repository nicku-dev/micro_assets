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

