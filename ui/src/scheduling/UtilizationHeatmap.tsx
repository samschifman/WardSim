// SPDX-License-Identifier: Apache-2.0
import { Skeleton, Stack, Text, Title } from "@mantine/core";
import dayjs from "dayjs";
import { useMemo } from "react";

import { EChart } from "../charts/EChart";
import type { EChartClickParams } from "../charts/EChart";
import { useDataVersion } from "../context/SimContext";
import { useFhirSearch } from "../fhir/useFhirSearch";
import { useFhirSearchParams } from "../fhir/useFhirSearchParams";
import type { FhirResource } from "../fhir/useFhirSearch";
import { MS_PER_DAY } from "./utils";

interface Location extends FhirResource {
  name?: string;
  type?: { coding?: { code?: string }[] }[];
}

interface Appointment extends FhirResource {
  start?: string;
  end?: string;
  participant?: {
    actor?: { reference?: string };
  }[];
}

interface UtilizationHeatmapProps {
  visibleStart: number;
  daysVisible: number;
  onCellClick?: (dayStartMs: number) => void;
}

function isOrRoom(loc: Location): boolean {
  return loc.type?.some((t) => t.coding?.some((c) => c.code === "OR")) ?? false;
}

function getLocationRef(appt: Appointment): string | null {
  const loc = appt.participant?.find((p) =>
    p.actor?.reference?.startsWith("Location/"),
  );
  return loc?.actor?.reference ?? null;
}

const HOUR_LABELS = Array.from({ length: 24 }, (_, i) =>
  `${String(i).padStart(2, "0")}:00`,
);

function formatTitle(startMs: number, daysVisible: number): string {
  const start = dayjs(startMs);
  if (daysVisible === 1) {
    return `OR Utilization — ${start.format("ddd, MMM D, YYYY")}`;
  }
  const end = start.add(daysVisible - 1, "day");
  if (start.year() === end.year() && start.month() === end.month()) {
    return `OR Utilization — ${start.format("MMM D")} – ${end.format("D, YYYY")}`;
  }
  return `OR Utilization — ${start.format("MMM D")} – ${end.format("MMM D, YYYY")}`;
}

export function UtilizationHeatmap({
  visibleStart,
  daysVisible,
  onCellClick,
}: UtilizationHeatmapProps) {
  const dv = useDataVersion();
  const { data: locations, loading } = useFhirSearch<Location>("Location", undefined, dv);
  const { data: appointments } = useFhirSearchParams<Appointment>(
    "Appointment",
    { _count: "500" },
    dv,
  );

  const orRooms = useMemo(() => locations.filter(isOrRoom), [locations]);

  const visibleEnd = visibleStart + daysVisible * MS_PER_DAY;

  const filteredAppointments = useMemo(
    () =>
      appointments.filter((a) => {
        if (!a.start || !a.end) return false;
        const s = new Date(a.start).getTime();
        const e = new Date(a.end).getTime();
        return !isNaN(s) && !isNaN(e) && s < visibleEnd && e > visibleStart;
      }),
    [appointments, visibleStart, visibleEnd],
  );

  const roomRefs = useMemo(
    () => orRooms.map((r) => `Location/${r.id}`),
    [orRooms],
  );
  const roomNames = useMemo(
    () => orRooms.map((r) => r.name ?? `OR ${r.id}`),
    [orRooms],
  );

  const singleDay = daysVisible === 1;

  const { heatmapData, xLabels, dayOffsets } = useMemo(() => {
    if (orRooms.length === 0 || filteredAppointments.length === 0) {
      return { heatmapData: [], xLabels: [] as string[], dayOffsets: [] as number[] };
    }

    if (singleDay) {
      const minutesByRoomHour = new Map<string, number>();
      const dayStart = visibleStart;

      for (const appt of filteredAppointments) {
        const locRef = getLocationRef(appt);
        const roomIdx = roomRefs.indexOf(locRef ?? "");
        if (roomIdx < 0) continue;

        const aStart = new Date(appt.start!).getTime();
        const aEnd = new Date(appt.end!).getTime();

        for (let hour = 0; hour < 24; hour++) {
          const hourStart = dayStart + hour * 3_600_000;
          const hourEnd = hourStart + 3_600_000;
          const overlapStart = Math.max(aStart, hourStart);
          const overlapEnd = Math.min(aEnd, hourEnd);
          if (overlapStart < overlapEnd) {
            const minutes = (overlapEnd - overlapStart) / 60_000;
            const key = `${hour}-${roomIdx}`;
            minutesByRoomHour.set(
              key,
              (minutesByRoomHour.get(key) ?? 0) + minutes,
            );
          }
        }
      }

      const data: [number, number, number][] = [];
      for (let hour = 0; hour < 24; hour++) {
        for (let room = 0; room < orRooms.length; room++) {
          const minutes = minutesByRoomHour.get(`${hour}-${room}`) ?? 0;
          data.push([hour, room, Math.round((minutes / 60) * 100)]);
        }
      }

      return { heatmapData: data, xLabels: HOUR_LABELS, dayOffsets: [] as number[] };
    }

    // Multi-day: one column per day, value = % of 24h used
    const labels: string[] = [];
    const offsets: number[] = [];
    for (let d = 0; d < daysVisible; d++) {
      const dayMs = visibleStart + d * MS_PER_DAY;
      labels.push(dayjs(dayMs).format("MMM D"));
      offsets.push(dayMs);
    }

    const minutesByRoomDay = new Map<string, number>();

    for (const appt of filteredAppointments) {
      const locRef = getLocationRef(appt);
      const roomIdx = roomRefs.indexOf(locRef ?? "");
      if (roomIdx < 0) continue;

      const aStart = new Date(appt.start!).getTime();
      const aEnd = new Date(appt.end!).getTime();

      for (let d = 0; d < daysVisible; d++) {
        const dayStart = offsets[d];
        const dayEnd = dayStart + MS_PER_DAY;
        const overlapStart = Math.max(aStart, dayStart);
        const overlapEnd = Math.min(aEnd, dayEnd);
        if (overlapStart < overlapEnd) {
          const minutes = (overlapEnd - overlapStart) / 60_000;
          const key = `${d}-${roomIdx}`;
          minutesByRoomDay.set(
            key,
            (minutesByRoomDay.get(key) ?? 0) + minutes,
          );
        }
      }
    }

    const data: [number, number, number][] = [];
    const totalMinutes = 24 * 60;
    for (let d = 0; d < daysVisible; d++) {
      for (let room = 0; room < orRooms.length; room++) {
        const minutes = minutesByRoomDay.get(`${d}-${room}`) ?? 0;
        data.push([d, room, Math.round((minutes / totalMinutes) * 100)]);
      }
    }

    return { heatmapData: data, xLabels: labels, dayOffsets: offsets };
  }, [
    orRooms,
    filteredAppointments,
    singleDay,
    visibleStart,
    daysVisible,
    roomRefs,
  ]);

  const handleClick = useMemo(() => {
    if (!onCellClick) return undefined;
    return (params: EChartClickParams) => {
      const d = params.data as [number, number, number] | undefined;
      if (!d) return;
      if (singleDay) {
        onCellClick(visibleStart);
      } else {
        const colIdx = d[0];
        onCellClick(dayOffsets[colIdx]);
      }
    };
  }, [onCellClick, singleDay, visibleStart, dayOffsets]);

  if (loading && locations.length === 0) return <Skeleton height={200} />;

  if (orRooms.length === 0 || heatmapData.length === 0) {
    return (
      <Stack gap="sm">
        <Title order={5}>OR Utilization</Title>
        <Text c="dimmed">No utilization data for this date range</Text>
      </Stack>
    );
  }

  const maxVal = Math.max(...heatmapData.map((d) => d[2]), 1);

  const option = {
    title: {
      text: formatTitle(visibleStart, daysVisible),
      left: "center" as const,
      textStyle: { fontSize: 14 },
    },
    tooltip: {
      position: "top" as const,
      formatter: (params: unknown) => {
        const p = params as { data?: [number, number, number] };
        if (!p.data) return "";
        const [col, roomIdx, pct] = p.data;
        const room = roomNames[roomIdx] ?? "";
        if (singleDay) {
          const dateStr = dayjs(visibleStart).format("MMM D");
          return `${room}<br/>${dateStr} ${HOUR_LABELS[col]}: ${pct}%`;
        }
        return `${room}<br/>${xLabels[col]}: ${pct}%`;
      },
    },
    grid: { left: 100, right: 40, top: 35, bottom: 40 },
    xAxis: {
      type: "category" as const,
      data: xLabels,
      splitArea: { show: true },
    },
    yAxis: {
      type: "category" as const,
      data: roomNames,
      splitArea: { show: true },
    },
    visualMap: {
      min: 0,
      max: maxVal,
      calculable: true,
      orient: "horizontal" as const,
      left: "center" as const,
      bottom: 0,
      inRange: {
        color: ["#e8f5e9", "#66bb6a", "#2e7d32"],
      },
    },
    series: [
      {
        type: "heatmap" as const,
        data: heatmapData,
        emphasis: {
          itemStyle: { shadowBlur: 10, shadowColor: "rgba(0,0,0,0.5)" },
        },
      },
    ],
  };

  return (
    <Stack gap="sm">
      <EChart
        option={option}
        style={{
          height: Math.max(200, orRooms.length * 60 + 100),
          cursor: onCellClick ? "pointer" : undefined,
        }}
        onChartClick={handleClick}
      />
    </Stack>
  );
}
