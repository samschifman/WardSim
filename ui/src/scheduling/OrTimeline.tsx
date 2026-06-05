// SPDX-License-Identifier: Apache-2.0
import {
  ActionIcon,
  Group,
  SegmentedControl,
  Skeleton,
  Stack,
  Text,
  Title,
} from "@mantine/core";
import { DatePickerInput } from "@mantine/dates";
import dayjs from "dayjs";
import moment from "moment";
import { useMemo } from "react";
import Timeline from "react-calendar-timeline";
import "react-calendar-timeline/lib/Timeline.css";
import { useNavigate } from "react-router-dom";

import { useDataVersion } from "../context/SimContext";
import { useFhirSearch } from "../fhir/useFhirSearch";
import { useFhirSearchParams } from "../fhir/useFhirSearchParams";
import type { FhirResource } from "../fhir/useFhirSearch";
import { MS_PER_DAY, startOfDayAt6 } from "./utils";

interface Location extends FhirResource {
  name?: string;
  type?: { coding?: { code?: string }[] }[];
}

interface EncounterLocation {
  location?: { reference?: string };
}

interface Encounter extends FhirResource {
  status?: string;
  type?: { text?: string; coding?: { display?: string }[] }[];
  subject?: { reference?: string; display?: string };
  location?: EncounterLocation[];
  period?: { start?: string; end?: string };
  extension?: {
    url?: string;
    valueCoding?: { code?: string; display?: string };
  }[];
}

interface Appointment extends FhirResource {
  status?: string;
  start?: string;
  end?: string;
  serviceType?: { text?: string; coding?: { display?: string }[] }[];
  description?: string;
  participant?: {
    actor?: { reference?: string; display?: string };
  }[];
}

const PHASE_COLORS: Record<string, string> = {
  "pre-op": "#90caf9",
  "in-or": "#42a5f5",
  surgery: "#1565c0",
  recovery: "#66bb6a",
  "pacu-discharge": "#a5d6a7",
};

const STATUS_COLORS: Record<string, string> = {
  booked: "#90caf9",
  arrived: "#42a5f5",
  fulfilled: "#66bb6a",
  cancelled: "#ef5350",
};

function isOrRoom(loc: Location): boolean {
  return loc.type?.some((t) => t.coding?.some((c) => c.code === "OR")) ?? false;
}

function getSurgicalPhase(enc: Encounter): string {
  const ext = enc.extension?.find(
    (e) =>
      e.url === "http://wardsim.dev/fhir/StructureDefinition/surgical-phase",
  );
  return ext?.valueCoding?.code ?? "";
}

function getLocationRef(item: Encounter | Appointment): string | null {
  const enc = item as Encounter;
  if (enc.location && Array.isArray(enc.location) && enc.location.length > 0) {
    return enc.location[0]?.location?.reference ?? null;
  }
  const appt = item as Appointment;
  if (appt.participant) {
    const loc = appt.participant.find((p) =>
      p.actor?.reference?.startsWith("Location/"),
    );
    return loc?.actor?.reference ?? null;
  }
  return null;
}

function getPatientName(item: Encounter | Appointment): string {
  if ("subject" in item) {
    return (item as Encounter).subject?.display ?? "";
  }
  const patient = (item as Appointment).participant?.find((p) =>
    p.actor?.reference?.startsWith("Patient/"),
  );
  return patient?.actor?.display ?? "";
}

function getCaseName(item: Encounter | Appointment): string {
  if ("type" in item && Array.isArray((item as Encounter).type)) {
    const enc = item as Encounter;
    return enc.type?.[0]?.text ?? enc.type?.[0]?.coding?.[0]?.display ?? "Case";
  }
  const appt = item as Appointment;
  return (
    appt.serviceType?.[0]?.text ??
    appt.serviceType?.[0]?.coding?.[0]?.display ??
    appt.description ??
    "Case"
  );
}

function formatDateRange(startMs: number, daysVisible: number): string {
  const start = dayjs(startMs);
  const end = start.add(daysVisible, "day");
  if (daysVisible === 1) {
    return start.format("ddd, MMM D, YYYY");
  }
  if (start.year() === end.year() && start.month() === end.month()) {
    return `${start.format("MMM D")} — ${end.subtract(1, "day").format("D, YYYY")}`;
  }
  return `${start.format("MMM D")} — ${end.subtract(1, "day").format("MMM D, YYYY")}`;
}

interface OrTimelineProps {
  visibleStart: number | null;
  daysVisible: number;
  onVisibleStartChange: (start: number) => void;
  onDaysVisibleChange: (days: number) => void;
  simTime?: string;
}

export function OrTimeline({
  visibleStart,
  daysVisible,
  onVisibleStartChange,
  onDaysVisibleChange,
  simTime,
}: OrTimelineProps) {
  const navigate = useNavigate();
  const dv = useDataVersion();
  const { data: locations, loading: locLoading } =
    useFhirSearch<Location>("Location", undefined, dv);
  const { data: encounters } = useFhirSearchParams<Encounter>("Encounter", {
    _count: "500",
  }, dv);
  const { data: appointments } = useFhirSearchParams<Appointment>(
    "Appointment",
    {
      _count: "500",
    },
    dv,
  );

  const orRooms = useMemo(() => locations.filter(isOrRoom), [locations]);

  const groups = useMemo(
    () =>
      orRooms.map((room) => ({
        id: `Location/${room.id}`,
        title: room.name ?? `OR ${room.id}`,
      })),
    [orRooms],
  );

  const items = useMemo(() => {
    type TimelineItem = {
      id: string;
      group: string;
      title: string;
      start_time: moment.Moment;
      end_time: moment.Moment;
      itemProps: {
        style: Record<string, string | number>;
        "data-appt-id"?: string;
      };
    };

    const result: TimelineItem[] = [];

    for (const appt of appointments) {
      if (!appt.start || !appt.end) continue;
      if (appt.status === "waitlist" || appt.status === "proposed") continue;
      const locRef = getLocationRef(appt);
      if (!locRef || !groups.some((g) => g.id === locRef)) continue;

      const caseName = getCaseName(appt);
      const patientName = getPatientName(appt);
      const isCancelled = appt.status === "cancelled";
      const color = STATUS_COLORS[appt.status ?? ""] ?? "#90caf9";

      result.push({
        id: `appt-${appt.id}`,
        group: locRef,
        title: `${caseName}${patientName ? ` — ${patientName}` : ""}`,
        start_time: moment(appt.start),
        end_time: moment(appt.end),
        itemProps: {
          style: {
            background: color,
            borderColor: color,
            color: "#fff",
            opacity: isCancelled ? 0.7 : 1,
            textDecoration: isCancelled ? "line-through" : "none",
          },
          "data-appt-id": appt.id,
        },
      });
    }

    for (const enc of encounters) {
      if (!enc.period?.start || !enc.period?.end) continue;
      const locRef = getLocationRef(enc);
      if (!locRef || !groups.some((g) => g.id === locRef)) continue;
      const encStart = moment(enc.period.start).valueOf();
      const encEnd = moment(enc.period.end).valueOf();
      const coveredByAppt = result.some(
        (i) => i.id.startsWith("appt-") && i.group === locRef &&
          i.start_time.valueOf() <= encStart && i.end_time.valueOf() >= encEnd,
      );
      if (coveredByAppt) continue;

      const phase = getSurgicalPhase(enc);
      const color = PHASE_COLORS[phase] ?? "#90caf9";

      result.push({
        id: `enc-${enc.id}`,
        group: locRef,
        title: getCaseName(enc),
        start_time: moment(enc.period.start),
        end_time: moment(enc.period.end),
        itemProps: {
          style: {
            background: color,
            borderColor: color,
            color: "#fff",
          },
        },
      });
    }

    return result;
  }, [appointments, encounters, groups]);

  const earliestStart = useMemo(() => {
    if (simTime) return startOfDayAt6(new Date(simTime));
    if (items.length === 0) return startOfDayAt6(new Date());
    const min = Math.min(...items.map((i) => i.start_time.valueOf()));
    return startOfDayAt6(new Date(min));
  }, [items, simTime]);

  const effectiveStart = visibleStart ?? earliestStart;
  const visibleEnd = effectiveStart + daysVisible * MS_PER_DAY;

  if (locLoading && locations.length === 0) return <Skeleton height={300} />;

  if (orRooms.length === 0) {
    return (
      <Stack gap="sm">
        <Title order={5}>OR Timeline</Title>
        <Text c="dimmed">No operating rooms found</Text>
      </Stack>
    );
  }

  const goNext = () =>
    onVisibleStartChange(effectiveStart + daysVisible * MS_PER_DAY);
  const goPrev = () =>
    onVisibleStartChange(effectiveStart - daysVisible * MS_PER_DAY);
  const goToday = () => onVisibleStartChange(
    startOfDayAt6(simTime ? new Date(simTime) : new Date()),
  );

  const handleDateChange = (date: Date | null) => {
    if (date) onVisibleStartChange(startOfDayAt6(date));
  };

  const handleDaysChange = (value: string) => {
    onDaysVisibleChange(Number(value));
  };

  const handleTimeChange = (
    newStart: number,
    newEnd: number,
    updateScrollCanvas: (start: number, end: number) => void,
  ) => {
    onVisibleStartChange(newStart);
    onDaysVisibleChange(Math.round((newEnd - newStart) / MS_PER_DAY) || 1);
    updateScrollCanvas(newStart, newEnd);
  };

  return (
    <Stack gap="sm">
      <Title order={5}>OR Timeline</Title>

      <Group gap="sm" wrap="wrap">
        <Group gap={4}>
          <ActionIcon variant="default" onClick={goPrev} aria-label="Previous">
            &larr;
          </ActionIcon>
          <ActionIcon
            variant="light"
            onClick={goToday}
            aria-label="Today"
            w={54}
          >
            Today
          </ActionIcon>
          <ActionIcon variant="default" onClick={goNext} aria-label="Next">
            &rarr;
          </ActionIcon>
        </Group>

        <DatePickerInput
          value={new Date(effectiveStart)}
          onChange={handleDateChange}
          size="xs"
          w={160}
          aria-label="Jump to date"
          popoverProps={{ withinPortal: true }}
        />

        <SegmentedControl
          size="xs"
          value={String(daysVisible)}
          onChange={handleDaysChange}
          data={[
            { label: "1 day", value: "1" },
            { label: "3 days", value: "3" },
            { label: "7 days", value: "7" },
          ]}
        />

        <Text size="sm" c="dimmed" style={{ alignSelf: "center" }}>
          {formatDateRange(effectiveStart, daysVisible)}
        </Text>
      </Group>

      <Timeline
        groups={groups}
        items={items}
        visibleTimeStart={effectiveStart}
        visibleTimeEnd={visibleEnd}
        onTimeChange={handleTimeChange}
        stackItems
        canMove={false}
        canResize={false}
        canChangeGroup={false}
        lineHeight={50}
        itemHeightRatio={0.75}
        onItemSelect={(itemId: string | number) => {
          const id = String(itemId);
          if (id.startsWith("appt-")) {
            navigate(`/ehr/appointment/${id.replace("appt-", "")}`);
          }
        }}
      />
    </Stack>
  );
}
