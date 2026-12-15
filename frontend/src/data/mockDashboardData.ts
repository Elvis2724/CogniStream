import type {
  DailyActivityPoint,
  DeveloperRow,
  KpiSummary,
  SourceDistributionPoint,
} from "../types/analytics";

/**
 * Week 1 simulated preview data derived from our 7-day mock telemetry profile.
 * Replaced dynamically by FastAPI + ClickHouse endpoints in Weeks 2-4.
 */
export const WEEK1_PREVIEW_KPIS: KpiSummary = {
  activeDevelopers: 6,
  totalFocusHours: 148.5,
  avgFlowSessionMinutes: 54,
  totalInterruptions: 284,
  contextSwitchingTaxPct: 24.8,
  focusEfficiencyPct: 75.2,
  isMock: true,
};

export const WEEK1_DAILY_FOCUS_SERIES: DailyActivityPoint[] = [
  { date: "Dec 08", focusHours: 22.4, disruptedHours: 6.8, interruptions: 46 },
  { date: "Dec 09", focusHours: 24.1, disruptedHours: 6.1, interruptions: 41 },
  { date: "Dec 10", focusHours: 20.6, disruptedHours: 7.9, interruptions: 55 },
  { date: "Dec 11", focusHours: 25.3, disruptedHours: 5.4, interruptions: 37 },
  { date: "Dec 12", focusHours: 23.0, disruptedHours: 6.7, interruptions: 48 },
  { date: "Dec 13", focusHours: 14.2, disruptedHours: 3.1, interruptions: 24 },
  { date: "Dec 14", focusHours: 18.9, disruptedHours: 4.5, interruptions: 33 },
];

export const WEEK1_SOURCE_DISTRIBUTION: SourceDistributionPoint[] = [
  { source: "VS Code / ActivityWatch", events: 1367 },
  { source: "Slack (Metadata Only)", events: 458 },
  { source: "GitHub", events: 204 },
  { source: "Jira", events: 150 },
];

export const WEEK1_DEVELOPER_PREVIEW: DeveloperRow[] = [
  {
    developerId: "dev-01",
    name: "Maya Lin",
    teamName: "Platform Core",
    focusHours: 29.4,
    avgSessionMinutes: 82,
    interruptions: 28,
    contextSwitchingTaxPct: 14.2,
  },
  {
    developerId: "dev-02",
    name: "Liam Patel",
    teamName: "Platform Core",
    focusHours: 20.1,
    avgSessionMinutes: 36,
    interruptions: 71,
    contextSwitchingTaxPct: 35.6,
  },
  {
    developerId: "dev-03",
    name: "Sofia Alvarez",
    teamName: "Product Experience",
    focusHours: 25.8,
    avgSessionMinutes: 58,
    interruptions: 42,
    contextSwitchingTaxPct: 21.5,
  },
  {
    developerId: "dev-04",
    name: "Noah Kim",
    teamName: "Product Experience",
    focusHours: 18.7,
    avgSessionMinutes: 31,
    interruptions: 76,
    contextSwitchingTaxPct: 38.4,
  },
  {
    developerId: "dev-05",
    name: "Arjun Nair",
    teamName: "Data & ML Infra",
    focusHours: 28.9,
    avgSessionMinutes: 74,
    interruptions: 31,
    contextSwitchingTaxPct: 16.1,
  },
  {
    developerId: "dev-06",
    name: "Elena Volkov",
    teamName: "Data & ML Infra",
    focusHours: 25.6,
    avgSessionMinutes: 53,
    interruptions: 36,
    contextSwitchingTaxPct: 23.0,
  },
];
