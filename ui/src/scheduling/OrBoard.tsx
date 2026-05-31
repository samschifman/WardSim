// SPDX-License-Identifier: Apache-2.0
import {
  Badge,
  Group,
  Paper,
  SimpleGrid,
  Skeleton,
  Stack,
  Text,
  Title,
} from "@mantine/core";

import { useDataVersion } from "../context/SimContext";
import { useFhirSearch } from "../fhir/useFhirSearch";
import { useFhirSearchParams } from "../fhir/useFhirSearchParams";
import type { FhirResource } from "../fhir/useFhirSearch";

interface Location extends FhirResource {
  name?: string;
  status?: string;
  operationalStatus?: { code?: string; display?: string };
  extension?: {
    url?: string;
    valueInstant?: string;
  }[];
  type?: {
    coding?: { code?: string; display?: string }[];
  }[];
}

interface Appointment extends FhirResource {
  status?: string;
  start?: string;
  end?: string;
  description?: string;
  serviceType?: { text?: string; coding?: { display?: string }[] }[];
  participant?: {
    actor?: { reference?: string; display?: string };
  }[];
}

function isOrRoom(loc: Location): boolean {
  return loc.type?.some((t) =>
    t.coding?.some((c) => c.code === "OR"),
  ) ?? false;
}

function formatTime(iso?: string): string {
  if (!iso) return "";
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso;
  return d.toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit", hour12: false });
}

function getCaseName(appt: Appointment): string {
  return (
    appt.serviceType?.[0]?.text ??
    appt.serviceType?.[0]?.coding?.[0]?.display ??
    appt.description ??
    "Unknown Case"
  );
}

function getPatientName(appt: Appointment): string {
  const patient = appt.participant?.find((p) =>
    p.actor?.reference?.startsWith("Patient/"),
  );
  return patient?.actor?.display ?? "Unknown Patient";
}

function deriveOrStatus(roomAppts: Appointment[]): { label: string; color: string } {
  const active = roomAppts.find((a) => a.status === "arrived");
  if (active) return { label: "In Use", color: "red" };
  const hasBooked = roomAppts.some((a) => a.status === "booked");
  const allFulfilled = roomAppts.length > 0 && roomAppts.every(
    (a) => a.status === "fulfilled" || a.status === "cancelled",
  );
  if (allFulfilled) return { label: "Complete", color: "green" };
  if (hasBooked) return { label: "Available", color: "green" };
  return { label: "Available", color: "green" };
}

function OrRoomCard({
  location,
  appointments,
}: {
  location: Location;
  appointments: Appointment[];
}) {
  const locationRef = `Location/${location.id}`;
  const roomAppts = appointments.filter((a) =>
    a.status !== "waitlist" &&
    a.status !== "proposed" &&
    a.participant?.some((p) => p.actor?.reference === locationRef),
  );

  const { label: statusLabel, color: statusColor } = deriveOrStatus(roomAppts);
  const activeCase = roomAppts.find((a) => a.status === "arrived");
  const nextCase = roomAppts.find((a) => a.status === "booked");
  const completedCount = roomAppts.filter(
    (a) => a.status === "fulfilled",
  ).length;

  return (
    <Paper p="md" withBorder radius="sm">
      <Stack gap="xs">
        <Group justify="space-between">
          <Text fw={700}>{location.name ?? "OR"}</Text>
          <Badge color={statusColor} variant="filled">
            {statusLabel}
          </Badge>
        </Group>
        {completedCount > 0 && (
          <Text size="xs" c="dimmed">
            {completedCount} of {roomAppts.length} cases complete
          </Text>
        )}
        {activeCase ? (
          <Paper p="xs" bg="var(--mantine-color-blue-0)" radius="xs">
            <Text size="sm" fw={600}>
              Current: {getCaseName(activeCase)}
            </Text>
            <Text size="xs" c="dimmed">
              {getPatientName(activeCase)} · {formatTime(activeCase.start)} – {formatTime(activeCase.end)}
            </Text>
          </Paper>
        ) : (
          <Text size="sm" c="dimmed">
            No active case
          </Text>
        )}
        {nextCase && (
          <Paper p="xs" bg="var(--mantine-color-gray-0)" radius="xs">
            <Text size="sm">
              Next: {getCaseName(nextCase)}
            </Text>
            <Text size="xs" c="dimmed">
              {getPatientName(nextCase)} · {formatTime(nextCase.start)}
            </Text>
          </Paper>
        )}
      </Stack>
    </Paper>
  );
}

export function OrBoard() {
  const dv = useDataVersion();
  const { data: locations, loading: locLoading } = useFhirSearch<Location>("Location", undefined, dv);
  const { data: appointments } = useFhirSearchParams<Appointment>("Appointment", {
    _count: "500",
  }, dv);

  if (locLoading && locations.length === 0) return <Skeleton height={200} />;

  const orRooms = locations.filter(isOrRoom);

  if (orRooms.length === 0) {
    return (
      <Stack gap="sm">
        <Title order={5}>OR Board</Title>
        <Text c="dimmed">No operating rooms found</Text>
      </Stack>
    );
  }

  return (
    <Stack gap="sm">
      <Title order={5}>OR Board</Title>
      <SimpleGrid cols={{ base: 1, sm: 2, md: 3 }}>
        {orRooms.map((room) => (
          <OrRoomCard
            key={room.id}
            location={room}
            appointments={appointments}
          />
        ))}
      </SimpleGrid>
    </Stack>
  );
}
