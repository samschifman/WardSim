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

const STATUS_COLORS: Record<string, string> = {
  available: "green",
  "in-use": "red",
  turnover: "yellow",
  blocked: "gray",
};

function isOrRoom(loc: Location): boolean {
  return loc.type?.some((t) =>
    t.coding?.some((c) => c.code === "OR"),
  ) ?? false;
}

function getOrStatus(loc: Location): string {
  return loc.operationalStatus?.display ?? loc.operationalStatus?.code ?? "Unknown";
}

function getStatusSince(loc: Location): string {
  const ext = loc.extension?.find(
    (e) => e.url === "http://wardsim.dev/fhir/StructureDefinition/or-status-since",
  );
  if (!ext?.valueInstant) return "";
  const d = new Date(ext.valueInstant);
  if (isNaN(d.getTime())) return "";
  return d.toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit", hour12: false });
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

function OrRoomCard({
  location,
  appointments,
}: {
  location: Location;
  appointments: Appointment[];
}) {
  const status = getOrStatus(location);
  const statusCode = location.operationalStatus?.code ?? "available";
  const since = getStatusSince(location);

  const locationRef = `Location/${location.id}`;
  const roomAppts = appointments.filter((a) =>
    a.participant?.some((p) => p.actor?.reference === locationRef),
  );

  const now = new Date();
  const currentCase = roomAppts.find((a) => {
    if (!a.start || !a.end) return false;
    return new Date(a.start) <= now && now <= new Date(a.end);
  });
  const nextCase = roomAppts.find((a) => {
    if (!a.start) return false;
    return new Date(a.start) > now;
  });

  return (
    <Paper p="md" withBorder radius="sm">
      <Stack gap="xs">
        <Group justify="space-between">
          <Text fw={700}>{location.name ?? "OR"}</Text>
          <Badge color={STATUS_COLORS[statusCode] ?? "gray"} variant="filled">
            {status}
          </Badge>
        </Group>
        {since && (
          <Text size="xs" c="dimmed">
            Since {since}
          </Text>
        )}
        {currentCase ? (
          <Paper p="xs" bg="var(--mantine-color-blue-0)" radius="xs">
            <Text size="sm" fw={600}>
              Current: {getCaseName(currentCase)}
            </Text>
            <Text size="xs" c="dimmed">
              {getPatientName(currentCase)} · {formatTime(currentCase.start)} – {formatTime(currentCase.end)}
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
    _count: "100",
  }, dv);

  if (locLoading) return <Skeleton height={200} />;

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
