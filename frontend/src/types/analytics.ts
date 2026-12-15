export type PageId =
  | "overview"
  | "developers"
  | "teams"
  | "interruptions"
  | "timeline"
  | "settings"
  | "login";

export type Granularity = "daily" | "weekly" | "monthly";

export interface FilterState {
  teamId: string;
  developerId: string;
  source: string;
  granularity: Granularity;
  dateRange: string;
}

export interface KpiSummary {
  activeDevelopers: number;
  totalFocusHours: number;
  avgFlowSessionMinutes: number;
  totalInterruptions: number;
  contextSwitchingTaxPct: number;
  focusEfficiencyPct: number;
  isMock: boolean;
}

export interface DailyActivityPoint {
  date: string;
  focusHours: number;
  disruptedHours: number;
  interruptions: number;
}

export interface SourceDistributionPoint {
  source: string;
  events: number;
}

export interface DeveloperRow {
  developerId: string;
  name: string;
  teamName: string;
  focusHours: number;
  avgSessionMinutes: number;
  interruptions: number;
  contextSwitchingTaxPct: number;
}

export interface DailyBaseSeriesPoint {
  date: string;
  ideHours: number;
  commits: number;
  events: number;
  interruptions: number;
}

export interface BaseMetricsResponse {
  storage_backend: string;
  is_mock: boolean;
  total_events: number;
  total_ide_hours: number;
  total_commits: number;
  total_pr_reviews: number;
  total_jira_transitions: number;
  total_slack_interruptions: number;
  daily_series: DailyBaseSeriesPoint[];
}
