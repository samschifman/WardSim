// SPDX-License-Identifier: Apache-2.0
import { useMemo } from "react";

import { EChart } from "../charts/EChart";
import type { EChartClickParams } from "../charts/EChart";
import {
  CATEGORY_COLORS,
  getCategory,
} from "./eventSummary";
import type { WardSimEvent } from "../types";

const CATEGORY_LABELS = ["lifecycle", "clinical", "metrics", "command-result", "error"] as const;

const ECHARTS_COLORS: Record<string, string> = {
  lifecycle: "#228be6",
  clinical: "#fd7e14",
  metrics: "#40c057",
  "command-result": "#7950f2",
  error: "#fa5252",
};

interface Props {
  events: WardSimEvent[];
  onSelectEvent?: (eventId: string) => void;
}

export function EventTimeline({ events, onSelectEvent }: Props) {
  const option = useMemo(() => {
    const seriesMap = new Map<string, { time: string; catIndex: number; eventId: string }[]>();
    for (const cat of CATEGORY_LABELS) {
      seriesMap.set(cat, []);
    }

    for (const evt of events) {
      const cat = getCategory(evt.type);
      const catIndex = CATEGORY_LABELS.indexOf(cat);
      seriesMap.get(cat)?.push({
        time: evt.simTime,
        catIndex,
        eventId: evt.id,
      });
    }

    const series = CATEGORY_LABELS.map((cat) => ({
      name: cat,
      type: "scatter" as const,
      data: (seriesMap.get(cat) ?? []).map((d) => [d.time, d.catIndex, d.eventId]),
      symbolSize: 10,
      itemStyle: { color: ECHARTS_COLORS[cat] ?? CATEGORY_COLORS[cat] },
    }));

    return {
      tooltip: {
        trigger: "item" as const,
        formatter: (params: unknown) => {
          const p = params as { data?: unknown[] };
          if (!Array.isArray(p.data)) return "";
          const [time, catIdx] = p.data as [string, number, string];
          return `${CATEGORY_LABELS[catIdx]}<br/>${time}`;
        },
      },
      legend: {
        data: [...CATEGORY_LABELS],
        bottom: 0,
      },
      grid: {
        left: 100,
        right: 20,
        top: 10,
        bottom: 40,
      },
      xAxis: {
        type: "time" as const,
      },
      yAxis: {
        type: "category" as const,
        data: [...CATEGORY_LABELS],
        axisLabel: {
          formatter: (val: string) =>
            val === "command-result" ? "command" : val,
        },
      },
      dataZoom: [{ type: "inside" as const }],
      series,
    };
  }, [events]);

  const handleClick = (params: EChartClickParams) => {
    const data = params.data as [string, number, string] | undefined;
    if (data && data[2] && onSelectEvent) {
      onSelectEvent(data[2]);
    }
  };

  return (
    <EChart
      option={option}
      style={{ height: 200 }}
      onChartClick={handleClick}
    />
  );
}
