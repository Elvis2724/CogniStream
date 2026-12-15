import type { BaseMetricsResponse } from "../types/analytics";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export async function fetchBaseMetrics(
  teamId: string,
  developerId: string = "all"
): Promise<BaseMetricsResponse> {
  const params = new URLSearchParams({
    team_id: teamId,
    developer_id: developerId,
  });
  const response = await fetch(`${API_BASE}/api/metrics/base?${params.toString()}`);
  if (!response.ok) {
    throw new Error(`API error (${response.status}): failed to fetch base metrics`);
  }
  return response.json() as Promise<BaseMetricsResponse>;
}
