// SPDX-License-Identifier: Apache-2.0
import { Skeleton, Stack, Text, Title } from "@mantine/core";
import { useMemo } from "react";

import { EChart } from "../charts/EChart";
import { useFhirSearch } from "../fhir/useFhirSearch";
import { useFhirSearchParams } from "../fhir/useFhirSearchParams";
import type { FhirResource } from "../fhir/useFhirSearch";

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

export function UtilizationHeatmap() {
  const { data: locations, loading } = useFhirSearch<Location>("Location");
  const { data: appointments } = useFhirSearchParams<Appointment>("Appointment", {
    _count: "200",
  });

  const orRooms = useMemo(() => locations.filter(isOrRoom), [locations]);

  const { heatmapData, roomNames } = useMemo(() => {
    if (orRooms.length === 0 || appointments.length === 0) {
      return { heatmapData: [], roomNames: [] };
    }

    const names = orRooms.map((r) => r.name ?? `OR ${r.id}`);
    const roomRefs = orRooms.map((r) => `Location/${r.id}`);

    const minutesByRoomHour = new Map<string, number>();

    for (const appt of appointments) {
      if (!appt.start || !appt.end) continue;
      const locRef = getLocationRef(appt);
      const roomIdx = roomRefs.indexOf(locRef ?? "");
      if (roomIdx < 0) continue;

      const start = new Date(appt.start);
      const end = new Date(appt.end);
      if (isNaN(start.getTime()) || isNaN(end.getTime())) continue;

      for (let hour = 0; hour < 24; hour++) {
        const hourStart = new Date(start);
        hourStart.setHours(hour, 0, 0, 0);
        const hourEnd = new Date(start);
        hourEnd.setHours(hour + 1, 0, 0, 0);

        const overlapStart = Math.max(start.getTime(), hourStart.getTime());
        const overlapEnd = Math.min(end.getTime(), hourEnd.getTime());
        if (overlapStart < overlapEnd) {
          const minutes = (overlapEnd - overlapStart) / 60000;
          const key = `${hour}-${roomIdx}`;
          minutesByRoomHour.set(key, (minutesByRoomHour.get(key) ?? 0) + minutes);
        }
      }
    }

    const data: [number, number, number][] = [];
    for (let hour = 0; hour < 24; hour++) {
      for (let room = 0; room < orRooms.length; room++) {
        const minutes = minutesByRoomHour.get(`${hour}-${room}`) ?? 0;
        const pct = Math.round((minutes / 60) * 100);
        data.push([hour, room, pct]);
      }
    }

    return { heatmapData: data, roomNames: names };
  }, [orRooms, appointments]);

  if (loading) return <Skeleton height={200} />;

  if (orRooms.length === 0 || heatmapData.length === 0) {
    return (
      <Stack gap="sm">
        <Title order={5}>OR Utilization</Title>
        <Text c="dimmed">No utilization data available</Text>
      </Stack>
    );
  }

  const maxVal = Math.max(...heatmapData.map((d) => d[2]), 1);

  const option = {
    title: { text: "OR Utilization by Hour", left: "center" as const, textStyle: { fontSize: 14 } },
    tooltip: {
      position: "top" as const,
      formatter: (params: unknown) => {
        const p = params as { data?: [number, number, number] };
        if (!p.data) return "";
        const [hour, roomIdx, pct] = p.data;
        return `${roomNames[roomIdx]}<br/>${HOUR_LABELS[hour]}: ${pct}%`;
      },
    },
    grid: { left: 100, right: 40, top: 35, bottom: 40 },
    xAxis: {
      type: "category" as const,
      data: HOUR_LABELS,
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
      <EChart option={option} style={{ height: Math.max(200, orRooms.length * 60 + 100) }} />
    </Stack>
  );
}
