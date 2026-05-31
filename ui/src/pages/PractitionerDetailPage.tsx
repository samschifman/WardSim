// SPDX-License-Identifier: Apache-2.0
import {
  Badge,
  Group,
  Paper,
  Skeleton,
  Stack,
  Table,
  Text,
  Title,
} from "@mantine/core";
import { useParams } from "react-router-dom";

import { useLoadVersion } from "../context/SimContext";
import { ResourceLink } from "../fhir/ResourceLink";
import { useFhirRead } from "../fhir/useFhirRead";
import { useFhirSearch } from "../fhir/useFhirSearch";
import { useFhirSearchParams } from "../fhir/useFhirSearchParams";
import type { FhirResource } from "../fhir/useFhirSearch";

interface HumanName {
  given?: string[];
  family?: string;
  prefix?: string[];
}

interface Practitioner extends FhirResource {
  name?: HumanName[];
  gender?: string;
  telecom?: { system?: string; value?: string; use?: string }[];
  qualification?: {
    code?: { text?: string; coding?: { display?: string }[] };
  }[];
}

interface PractitionerRole extends FhirResource {
  code?: { text?: string; coding?: { display?: string; code?: string }[] }[];
  specialty?: {
    text?: string;
    coding?: { display?: string; code?: string }[];
  }[];
  location?: { reference?: string; display?: string }[];
}

interface Appointment extends FhirResource {
  status?: string;
  start?: string;
  description?: string;
  serviceType?: { text?: string; coding?: { display?: string }[] }[];
  participant?: {
    actor?: { reference?: string; display?: string };
  }[];
}

interface Schedule extends FhirResource {
  actor?: { reference?: string; display?: string }[];
  active?: boolean;
}

interface Slot extends FhirResource {
  schedule?: { reference?: string };
  status?: string;
  start?: string;
  end?: string;
  extension?: {
    url?: string;
    valueCoding?: { code?: string; display?: string };
  }[];
}

function getShiftType(slot: Slot): string {
  const ext = slot.extension?.find(
    (e) => e.url === "http://wardsim.dev/fhir/StructureDefinition/shift-type",
  );
  return ext?.valueCoding?.display ?? ext?.valueCoding?.code ?? "—";
}

function formatShiftTime(iso?: string): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso;
  return d.toLocaleString("en-US", {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
}

function isOnDuty(slot: Slot): boolean {
  if (!slot.start || !slot.end) return false;
  const now = new Date();
  return new Date(slot.start) <= now && now <= new Date(slot.end);
}

function formatName(p: Practitioner): string {
  const n = p.name?.[0];
  if (!n) return "Unknown";
  const prefix = n.prefix?.join(" ") ?? "";
  const name = `${n.given?.join(" ") ?? ""} ${n.family ?? ""}`.trim();
  return prefix ? `${prefix} ${name}` : name;
}

export function PractitionerDetailPage() {
  const { id } = useParams<{ id: string }>();
  const dv = useLoadVersion();
  const {
    data: practitioner,
    loading,
    error,
  } = useFhirRead<Practitioner>("Practitioner", id, dv);

  const { data: roles } = useFhirSearchParams<PractitionerRole>(
    "PractitionerRole",
    { practitioner: `Practitioner/${id}` },
    dv,
  );

  const { data: appointments } = useFhirSearchParams<Appointment>(
    "Appointment",
    { practitioner: `Practitioner/${id}` },
    dv,
  );

  const { data: allSchedules } = useFhirSearch<Schedule>("Schedule", undefined, dv);

  const { data: allSlots } = useFhirSearchParams<Slot>("Slot", {
    _count: "100",
  }, dv);

  const roleIds = new Set(roles.map((r) => `PractitionerRole/${r.id}`));
  const practRef = `Practitioner/${id}`;
  const matchingSchedules = allSchedules.filter((s) =>
    s.actor?.some(
      (a) =>
        a.reference === practRef ||
        (a.reference && roleIds.has(a.reference)),
    ),
  );
  const practScheduleIds = new Set(
    matchingSchedules.map((s) => `Schedule/${s.id}`),
  );
  const practSlots = allSlots.filter(
    (s) => s.schedule?.reference && practScheduleIds.has(s.schedule.reference),
  );

  if (loading)
    return (
      <Stack gap="md">
        <Skeleton height={24} width={250} />
        <Skeleton height={120} />
        <Skeleton height={100} />
      </Stack>
    );
  if (error)
    return <Text c="red">Error loading practitioner: {error.message}</Text>;
  if (!practitioner)
    return <Text c="dimmed">Practitioner not found</Text>;

  return (
    <Stack gap="md">
      <Title order={3}>{formatName(practitioner)}</Title>

      {(practitioner.telecom?.length || practitioner.qualification?.length) && (
        <Paper p="md" withBorder>
          <Stack gap="xs">
            {practitioner.telecom?.map((t, i) => (
              <Group key={i}>
                <Text fw={600} w={120}>
                  {t.system ?? "Contact"}:
                </Text>
                <Text>
                  {t.value ?? "—"} {t.use ? `(${t.use})` : ""}
                </Text>
              </Group>
            ))}
            {practitioner.qualification?.map((q, i) => (
              <Group key={i}>
                <Text fw={600} w={120}>
                  Qualification:
                </Text>
                <Text>
                  {q.code?.text ?? q.code?.coding?.[0]?.display ?? "—"}
                </Text>
              </Group>
            ))}
          </Stack>
        </Paper>
      )}

      {roles.length > 0 && (
        <>
          <Title order={5}>Roles & Specialties</Title>
          <Table striped highlightOnHover>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Role</Table.Th>
                <Table.Th>Specialty</Table.Th>
                <Table.Th>Location</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {roles.map((r, i) => (
                <Table.Tr key={r.id ?? i}>
                  <Table.Td>
                    {r.code?.[0]?.text ??
                      r.code?.[0]?.coding?.[0]?.display ??
                      "—"}
                  </Table.Td>
                  <Table.Td>
                    {r.specialty?.[0]?.text ??
                      r.specialty?.[0]?.coding?.[0]?.display ??
                      "—"}
                  </Table.Td>
                  <Table.Td>
                    <ResourceLink
                      reference={r.location?.[0]?.reference}
                      display={r.location?.[0]?.display}
                    />
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </>
      )}

      <Title order={5}>Schedule</Title>
      {practSlots.length === 0 ? (
        <Text c="dimmed">No shift data available</Text>
      ) : (
        <Table striped highlightOnHover>
          <Table.Thead>
            <Table.Tr>
              <Table.Th>Shift Type</Table.Th>
              <Table.Th>Start</Table.Th>
              <Table.Th>End</Table.Th>
              <Table.Th>Status</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {practSlots.map((slot, i) => (
              <Table.Tr key={slot.id ?? i}>
                <Table.Td>{getShiftType(slot)}</Table.Td>
                <Table.Td>{formatShiftTime(slot.start)}</Table.Td>
                <Table.Td>{formatShiftTime(slot.end)}</Table.Td>
                <Table.Td>
                  <Badge
                    size="sm"
                    color={isOnDuty(slot) ? "green" : "gray"}
                    variant={isOnDuty(slot) ? "filled" : "light"}
                  >
                    {isOnDuty(slot) ? "On Duty" : slot.status ?? "—"}
                  </Badge>
                </Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      )}

      {appointments.length > 0 && (
        <>
          <Title order={5}>Appointments</Title>
          <Table striped highlightOnHover>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Status</Table.Th>
                <Table.Th>Start</Table.Th>
                <Table.Th>Type</Table.Th>
                <Table.Th>Link</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {appointments.map((a, i) => (
                <Table.Tr key={a.id ?? i}>
                  <Table.Td>
                    <Badge size="sm" variant="light">
                      {a.status ?? "—"}
                    </Badge>
                  </Table.Td>
                  <Table.Td>{a.start ?? "—"}</Table.Td>
                  <Table.Td>
                    {a.serviceType?.[0]?.text ??
                      a.serviceType?.[0]?.coding?.[0]?.display ??
                      a.description ??
                      "—"}
                  </Table.Td>
                  <Table.Td>
                    <ResourceLink
                      reference={`Appointment/${a.id}`}
                      display="View"
                    />
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </>
      )}
    </Stack>
  );
}
