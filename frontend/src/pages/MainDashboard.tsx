import { useEffect, useState } from "react";
import {
  AreaChart,
  Badge,
  BarChart,
  Card,
  DonutChart,
  Flex,
  Grid,
  Metric,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRow,
  Text,
  Title,
} from "@tremor/react";
import { fetchBaseMetrics } from "../api/client";
import { KpiGrid } from "../components/KpiGrid";
import {
  WEEK1_DAILY_FOCUS_SERIES,
  WEEK1_DEVELOPER_PREVIEW,
  WEEK1_PREVIEW_KPIS,
  WEEK1_SOURCE_DISTRIBUTION,
} from "../data/mockDashboardData";
import type { BaseMetricsResponse, FilterState } from "../types/analytics";

interface MainDashboardProps {
  filters: FilterState;
}

export function MainDashboard({ filters }: MainDashboardProps) {
  const [baseMetrics, setBaseMetrics] = useState<BaseMetricsResponse | null>(null);
  const [apiStatus, setApiStatus] = useState<"loading" | "connected" | "offline">("loading");

  useEffect(() => {
    let active = true;
    setApiStatus("loading");
    fetchBaseMetrics(filters.teamId, filters.developerId)
      .then((data) => {
        if (!active) return;
        setBaseMetrics(data);
        setApiStatus("connected");
      })
      .catch(() => {
        if (!active) return;
        setApiStatus("offline");
      });
    return () => {
      active = false;
    };
  }, [filters.teamId, filters.developerId]);

  const filteredDevelopers =
    filters.teamId === "all"
      ? WEEK1_DEVELOPER_PREVIEW
      : WEEK1_DEVELOPER_PREVIEW.filter((dev) => {
          if (filters.teamId === "team-platform") return dev.teamName === "Platform Core";
          if (filters.teamId === "team-frontend") return dev.teamName === "Product Experience";
          if (filters.teamId === "team-data") return dev.teamName === "Data & ML Infra";
          return true;
        });

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-1 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <Title className="text-2xl font-bold tracking-tight">Developer Focus Overview</Title>
          <Text>
            Observable flow-state blocks, base engineering telemetry, and context-switching tax ({filters.granularity} view).
          </Text>
        </div>
        <div className="flex items-center gap-2">
          <Badge color={apiStatus === "connected" ? "emerald" : apiStatus === "loading" ? "amber" : "slate"}>
            {apiStatus === "connected"
              ? `API Connected (${baseMetrics?.storage_backend})`
              : apiStatus === "loading"
                ? "Connecting to FastAPI..."
                : "API Offline — Preview Baseline"}
          </Badge>
        </div>
      </div>

      {/* Week 2 Base Metrics Strip (Live from /api/metrics/base when backend is running) */}
      <Grid numItemsSm={2} numItemsLg={4} className="gap-4">
        <Card>
          <Text>Total Commits</Text>
          <Metric className="mt-1">
            {baseMetrics ? baseMetrics.total_commits.toLocaleString() : "—"}
          </Metric>
          <Text className="mt-1 text-xs text-slate-500">GitHub PushEvents processed</Text>
        </Card>
        <Card>
          <Text>Activity Events</Text>
          <Metric className="mt-1">
            {baseMetrics ? baseMetrics.total_events.toLocaleString() : "2,179"}
          </Metric>
          <Text className="mt-1 text-xs text-slate-500">Deduplicated unified records</Text>
        </Card>
        <Card>
          <Text>Total IDE Hours</Text>
          <Metric className="mt-1">
            {baseMetrics ? `${baseMetrics.total_ide_hours.toFixed(1)}h` : "—"}
          </Metric>
          <Text className="mt-1 text-xs text-slate-500">VS Code / ActivityWatch focus</Text>
        </Card>
        <Card>
          <Text>PR Reviews &amp; Jira Transitions</Text>
          <Metric className="mt-1">
            {baseMetrics
              ? `${baseMetrics.total_pr_reviews} / ${baseMetrics.total_jira_transitions}`
              : "—"}
          </Metric>
          <Text className="mt-1 text-xs text-slate-500">Code reviews &amp; workflow shifts</Text>
        </Card>
      </Grid>

      <KpiGrid kpis={WEEK1_PREVIEW_KPIS} />

      <Grid numItemsLg={3} className="gap-6">
        <Card className="lg:col-span-2">
          <Flex alignItems="center" justifyContent="between">
            <div>
              <Title>
                {baseMetrics ? "Daily IDE Hours & Interruptions (Backend)" : "Focus vs. Disrupted Time"}
              </Title>
              <Text>
                {baseMetrics
                  ? "Aggregated via Polars / ClickHouse from /api/metrics/base"
                  : "Estimated uninterrupted IDE hours compared with context-switch overhead"}
              </Text>
            </div>
            <Badge color="indigo">{baseMetrics ? "Live API" : "Preview"}</Badge>
          </Flex>
          {baseMetrics ? (
            <BarChart
              className="mt-4 h-72"
              data={baseMetrics.daily_series}
              index="date"
              categories={["ideHours", "commits", "interruptions"]}
              colors={["indigo", "emerald", "amber"]}
              showAnimation
            />
          ) : (
            <AreaChart
              className="mt-4 h-72"
              data={WEEK1_DAILY_FOCUS_SERIES}
              index="date"
              categories={["focusHours", "disruptedHours"]}
              colors={["indigo", "rose"]}
              valueFormatter={(val: number) => `${val.toFixed(1)}h`}
              showAnimation
            />
          )}
        </Card>

        <Card>
          <Title>Telemetry Event Mix</Title>
          <Text>Normalized events ingested across connected tools</Text>
          <DonutChart
            className="mt-6 h-56"
            data={WEEK1_SOURCE_DISTRIBUTION}
            category="events"
            index="source"
            colors={["indigo", "amber", "emerald", "cyan"]}
            valueFormatter={(val: number) => `${val.toLocaleString()} events`}
            showAnimation
          />
          <div className="mt-4 space-y-1.5 text-xs text-slate-500 dark:text-slate-400">
            {WEEK1_SOURCE_DISTRIBUTION.map((item) => (
              <div key={item.source} className="flex justify-between">
                <span>{item.source}</span>
                <span className="font-mono font-medium text-slate-700 dark:text-slate-200">
                  {item.events}
                </span>
              </div>
            ))}
          </div>
        </Card>
      </Grid>

      <Card>
        <Flex alignItems="center" justifyContent="between">
          <div>
            <Title>Team &amp; Developer Snapshot (Simulated Baseline)</Title>
            <Text>
              Individual metrics are restricted to authorized views and paired with team-level context.
            </Text>
          </div>
          <Badge color="slate">{filteredDevelopers.length} shown</Badge>
        </Flex>
        <Table className="mt-4">
          <TableHead>
            <TableRow>
              <TableHeaderCell>Developer</TableHeaderCell>
              <TableHeaderCell>Team</TableHeaderCell>
              <TableHeaderCell>Focus Hours</TableHeaderCell>
              <TableHeaderCell>Avg Session</TableHeaderCell>
              <TableHeaderCell>Interruptions</TableHeaderCell>
              <TableHeaderCell>Context-Switching Tax</TableHeaderCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {filteredDevelopers.map((dev) => (
              <TableRow key={dev.developerId}>
                <TableCell className="font-medium text-slate-900 dark:text-slate-100">
                  {dev.name}
                </TableCell>
                <TableCell>{dev.teamName}</TableCell>
                <TableCell className="font-mono">{dev.focusHours.toFixed(1)}h</TableCell>
                <TableCell className="font-mono">{dev.avgSessionMinutes}m</TableCell>
                <TableCell className="font-mono">{dev.interruptions}</TableCell>
                <TableCell>
                  <Badge color={dev.contextSwitchingTaxPct > 30 ? "rose" : "emerald"}>
                    {dev.contextSwitchingTaxPct.toFixed(1)}%
                  </Badge>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Card>
    </div>
  );
}
