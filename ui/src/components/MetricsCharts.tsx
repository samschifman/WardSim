// SPDX-License-Identifier: Apache-2.0
import { SimpleGrid, Stack, Text, Title } from "@mantine/core";
import { useMemo } from "react";

import { EChart } from "../charts/EChart";
import type { WardSimEvent } from "../types";

import type { CaseOutcomeRecord } from "../types";

interface Props {
  events: WardSimEvent[];
}

interface MetricsPoint {
  time: string;
  utilizationPct: number | null;
  turnoverMinAvg: number | null;
  cancellations: number;
  caseOutcomes: CaseOutcomeRecord[];
}

function extractMetrics(events: WardSimEvent[]): MetricsPoint[] {
  const points: MetricsPoint[] = [];
  for (const evt of events) {
    if (evt.type !== "metrics.updated") continue;
    const p = evt.payload;
    points.push({
      time: evt.simTime,
      utilizationPct: typeof p.utilizationPct === "number" ? p.utilizationPct : null,
      turnoverMinAvg: typeof p.turnoverMinAvg === "number" ? p.turnoverMinAvg : null,
      cancellations: typeof p.cancellations === "number" ? p.cancellations : 0,
      caseOutcomes: Array.isArray(p.caseOutcomes) ? p.caseOutcomes : [],
    });
  }
  return points;
}

export function MetricsCharts({ events }: Props) {
  const points = useMemo(() => extractMetrics(events), [events]);

  const utilizationOption = useMemo(
    () => ({
      title: { text: "OR Utilization", left: "center" as const, textStyle: { fontSize: 14 } },
      tooltip: { trigger: "axis" as const },
      grid: { left: 50, right: 20, top: 35, bottom: 30 },
      xAxis: { type: "time" as const },
      yAxis: { type: "value" as const, name: "%", min: 0, max: 100 },
      series: [
        {
          type: "line" as const,
          name: "Utilization",
          data: points
            .filter((p) => p.utilizationPct !== null)
            .map((p) => [p.time, p.utilizationPct]),
          smooth: true,
          itemStyle: { color: "#228be6" },
          areaStyle: { opacity: 0.1 },
        },
      ],
    }),
    [points],
  );

  const turnoverOption = useMemo(
    () => ({
      title: { text: "Avg Turnover Time", left: "center" as const, textStyle: { fontSize: 14 } },
      tooltip: { trigger: "axis" as const },
      grid: { left: 50, right: 20, top: 35, bottom: 30 },
      xAxis: { type: "time" as const },
      yAxis: { type: "value" as const, name: "min", min: 0 },
      series: [
        {
          type: "line" as const,
          name: "Turnover",
          data: points
            .filter((p) => p.turnoverMinAvg !== null)
            .map((p) => [p.time, p.turnoverMinAvg]),
          smooth: true,
          itemStyle: { color: "#40c057" },
          areaStyle: { opacity: 0.1 },
        },
      ],
    }),
    [points],
  );

  const cancellationOption = useMemo(
    () => ({
      title: { text: "Cancellations", left: "center" as const, textStyle: { fontSize: 14 } },
      tooltip: { trigger: "axis" as const },
      grid: { left: 50, right: 20, top: 35, bottom: 30 },
      xAxis: { type: "time" as const },
      yAxis: { type: "value" as const, min: 0, minInterval: 1 },
      series: [
        {
          type: "bar" as const,
          name: "Cancellations",
          data: points.map((p) => [p.time, p.cancellations]),
          itemStyle: { color: "#fa5252" },
        },
      ],
    }),
    [points],
  );

  const latestOutcomes = useMemo(() => {
    for (let i = points.length - 1; i >= 0; i--) {
      if (points[i].caseOutcomes.length > 0) return points[i].caseOutcomes;
    }
    return [];
  }, [points]);

  const outcomesOption = useMemo(() => {
    const counts = { saved: 0, rescheduled: 0, cancelled: 0 };
    for (const o of latestOutcomes) {
      if (o.outcome in counts) counts[o.outcome as keyof typeof counts]++;
    }
    const data = [
      { name: "Saved", value: counts.saved, itemStyle: { color: "#40c057" } },
      { name: "Rescheduled", value: counts.rescheduled, itemStyle: { color: "#fab005" } },
      { name: "Cancelled", value: counts.cancelled, itemStyle: { color: "#fa5252" } },
    ].filter((d) => d.value > 0);

    return {
      title: { text: "Case Outcomes", left: "center" as const, textStyle: { fontSize: 14 } },
      tooltip: { trigger: "item" as const },
      series: [
        {
          type: "pie" as const,
          radius: ["40%", "70%"],
          data,
          label: { formatter: "{b}: {c}" },
        },
      ],
    };
  }, [latestOutcomes]);

  if (points.length === 0) {
    return (
      <Text size="sm" c="dimmed">
        No metrics history yet
      </Text>
    );
  }

  return (
    <Stack gap="sm">
      <Title order={5}>KPI Trends</Title>
      <SimpleGrid cols={{ base: 1, md: 2, lg: 4 }}>
        <EChart option={utilizationOption} style={{ height: 220 }} />
        <EChart option={turnoverOption} style={{ height: 220 }} />
        <EChart option={cancellationOption} style={{ height: 220 }} />
        {latestOutcomes.length > 0 && (
          <EChart option={outcomesOption} style={{ height: 220 }} />
        )}
      </SimpleGrid>
    </Stack>
  );
}
