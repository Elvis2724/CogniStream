import {
  Badge,
  BadgeDelta,
  Card,
  Flex,
  Grid,
  Metric,
  ProgressBar,
  Text,
} from "@tremor/react";
import type { KpiSummary } from "../types/analytics";

interface KpiGridProps {
  kpis: KpiSummary;
}

export function KpiGrid({ kpis }: KpiGridProps) {
  return (
    <Grid numItemsSm={2} numItemsLg={3} className="gap-4">
      <Card decoration="top" decorationColor="indigo">
        <Flex alignItems="start">
          <div>
            <Text>Total Active Developers</Text>
            <Metric className="mt-1">{kpis.activeDevelopers}</Metric>
          </div>
          <Badge color="emerald">Opted-In</Badge>
        </Flex>
        <Text className="mt-3 text-xs text-slate-500 dark:text-slate-400">
          Across 3 engineering teams (consent verified)
        </Text>
      </Card>

      <Card decoration="top" decorationColor="emerald">
        <Flex alignItems="start">
          <div>
            <Text>Total Focus Hours</Text>
            <Metric className="mt-1">{kpis.totalFocusHours.toFixed(1)}h</Metric>
          </div>
          <BadgeDelta deltaType="moderateIncrease">+6.4%</BadgeDelta>
        </Flex>
        <Text className="mt-3 text-xs text-slate-500 dark:text-slate-400">
          Estimated uninterrupted IDE coding blocks
        </Text>
      </Card>

      <Card decoration="top" decorationColor="cyan">
        <Flex alignItems="start">
          <div>
            <Text>Avg Flow Session Duration</Text>
            <Metric className="mt-1">{kpis.avgFlowSessionMinutes} min</Metric>
          </div>
          <BadgeDelta deltaType="increase">+4 min</BadgeDelta>
        </Flex>
        <Text className="mt-3 text-xs text-slate-500 dark:text-slate-400">
          Target deep-work threshold: 45 min
        </Text>
      </Card>

      <Card decoration="top" decorationColor="amber">
        <Flex alignItems="start">
          <div>
            <Text>Total Interruptions</Text>
            <Metric className="mt-1">{kpis.totalInterruptions}</Metric>
          </div>
          <BadgeDelta deltaType="moderateDecrease">-5.1%</BadgeDelta>
        </Flex>
        <Text className="mt-3 text-xs text-slate-500 dark:text-slate-400">
          Slack notifications, task switches &amp; alerts
        </Text>
      </Card>

      <Card decoration="top" decorationColor="rose">
        <Flex alignItems="start">
          <div>
            <Text>Context-Switching Tax</Text>
            <Metric className="mt-1">{kpis.contextSwitchingTaxPct.toFixed(1)}%</Metric>
          </div>
          <Badge color="rose">Estimated</Badge>
        </Flex>
        <ProgressBar value={kpis.contextSwitchingTaxPct} color="rose" className="mt-3" />
      </Card>

      <Card decoration="top" decorationColor="violet">
        <Flex alignItems="start">
          <div>
            <Text>Focus Efficiency</Text>
            <Metric className="mt-1">{kpis.focusEfficiencyPct.toFixed(1)}%</Metric>
          </div>
          <Badge color="violet">7-Day Avg</Badge>
        </Flex>
        <ProgressBar value={kpis.focusEfficiencyPct} color="violet" className="mt-3" />
      </Card>
    </Grid>
  );
}
