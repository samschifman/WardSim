// SPDX-License-Identifier: Apache-2.0
import {
  Badge,
  Button,
  Group,
  Skeleton,
  Stack,
  Table,
  Text,
  Title,
} from "@mantine/core";
import { useNavigate } from "react-router-dom";

import { useDataVersion } from "../context/SimContext";
import { ResourceLink } from "../fhir/ResourceLink";
import { useFhirSearch } from "../fhir/useFhirSearch";
import { useFhirSearchParams } from "../fhir/useFhirSearchParams";
import type { FhirResource } from "../fhir/useFhirSearch";

interface PractitionerRole extends FhirResource {
  practitioner?: { reference?: string; display?: string };
  code?: { text?: string; coding?: { display?: string; code?: string }[] }[];
  specialty?: { text?: string; coding?: { display?: string }[] }[];
  location?: { reference?: string; display?: string }[];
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

interface Schedule extends FhirResource {
  actor?: { reference?: string; display?: string }[];
  active?: boolean;
}

function getShiftType(slot: Slot): string {
  const ext = slot.extension?.find(
    (e) => e.url === "http://wardsim.dev/fhir/StructureDefinition/shift-type",
  );
  return ext?.valueCoding?.display ?? ext?.valueCoding?.code ?? "—";
}

function formatTimeRange(start?: string, end?: string): string {
  if (!start || !end) return "—";
  const fmt = (iso: string) => {
    const d = new Date(iso);
    if (isNaN(d.getTime())) return iso;
    return d.toLocaleTimeString("en-US", {
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    });
  };
  return `${fmt(start)} – ${fmt(end)}`;
}

function overlapsRange(
  slot: Slot,
  rangeStart: number,
  rangeEnd: number,
): boolean {
  if (!slot.start || !slot.end) return false;
  const slotStart = new Date(slot.start).getTime();
  const slotEnd = new Date(slot.end).getTime();
  return slotStart < rangeEnd && slotEnd > rangeStart;
}

function practitionerIdFromSchedule(schedule: Schedule): string | null {
  for (const actor of schedule.actor ?? []) {
    const ref = actor.reference;
    if (
      ref?.startsWith("PractitionerRole/") ||
      ref?.startsWith("Practitioner/")
    ) {
      return ref;
    }
  }
  return null;
}

interface CareTeamPanelProps {
  visibleStart: number;
  visibleEnd: number;
}

export function CareTeamPanel({ visibleStart, visibleEnd }: CareTeamPanelProps) {
  const navigate = useNavigate();
  const dv = useDataVersion();
  const { data: roles, loading: rolesLoading } =
    useFhirSearch<PractitionerRole>("PractitionerRole", undefined, dv);
  const { data: schedules } = useFhirSearch<Schedule>("Schedule", undefined, dv);
  const { data: slots } = useFhirSearchParams<Slot>("Slot", {
    _count: "500",
  }, dv);

  if (rolesLoading && roles.length === 0) return <Skeleton height={200} />;

  const schedulesByPractitioner = new Map<string, Schedule[]>();
  for (const sched of schedules) {
    const practRef = practitionerIdFromSchedule(sched);
    if (practRef) {
      const existing = schedulesByPractitioner.get(practRef) ?? [];
      existing.push(sched);
      schedulesByPractitioner.set(practRef, existing);
    }
  }

  const slotsBySchedule = new Map<string, Slot[]>();
  for (const slot of slots) {
    const schedRef = slot.schedule?.reference;
    if (schedRef) {
      const existing = slotsBySchedule.get(schedRef) ?? [];
      existing.push(slot);
      slotsBySchedule.set(schedRef, existing);
    }
  }

  function getStaffSlots(practRef: string): Slot[] {
    const scheds = schedulesByPractitioner.get(practRef) ?? [];
    const result: Slot[] = [];
    for (const sched of scheds) {
      const ref = `Schedule/${sched.id}`;
      result.push(...(slotsBySchedule.get(ref) ?? []));
    }
    return result;
  }

  const activeRoles = roles.filter((r) => r.active !== false);

  const scheduledRoles = activeRoles.filter((role) => {
    const practRef = role.practitioner?.reference ?? "";
    const roleRef = `PractitionerRole/${role.id}`;
    const staffSlots = getStaffSlots(practRef).concat(getStaffSlots(roleRef));
    return staffSlots.some((s) => overlapsRange(s, visibleStart, visibleEnd));
  });

  return (
    <Stack gap="sm">
      <Title order={5}>Care Team</Title>
      {scheduledRoles.length === 0 ? (
        <Text c="dimmed">No staff scheduled for this time range</Text>
      ) : (
        <Table striped highlightOnHover>
          <Table.Thead>
            <Table.Tr>
              <Table.Th>Name</Table.Th>
              <Table.Th>Role</Table.Th>
              <Table.Th>Specialty</Table.Th>
              <Table.Th>Status</Table.Th>
              <Table.Th>Shift</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {scheduledRoles.map((role, i) => {
              const practRef = role.practitioner?.reference ?? "";
              const roleRef = `PractitionerRole/${role.id}`;
              const staffSlots = getStaffSlots(practRef).concat(
                getStaffSlots(roleRef),
              );
              const matchingSlot = staffSlots.find((s) =>
                overlapsRange(s, visibleStart, visibleEnd),
              );

              return (
                <Table.Tr key={role.id ?? i}>
                  <Table.Td>
                    <ResourceLink
                      reference={role.practitioner?.reference}
                      display={role.practitioner?.display}
                    />
                  </Table.Td>
                  <Table.Td>
                    {role.code?.[0]?.text ??
                      role.code?.[0]?.coding?.[0]?.display ??
                      "—"}
                  </Table.Td>
                  <Table.Td>
                    {role.specialty?.[0]?.text ??
                      role.specialty?.[0]?.coding?.[0]?.display ??
                      "—"}
                  </Table.Td>
                  <Table.Td>
                    <Badge size="sm" color="green" variant="filled">
                      Scheduled
                    </Badge>
                  </Table.Td>
                  <Table.Td>
                    {matchingSlot
                      ? `${getShiftType(matchingSlot)} ${formatTimeRange(matchingSlot.start, matchingSlot.end)}`
                      : "—"}
                  </Table.Td>
                </Table.Tr>
              );
            })}
          </Table.Tbody>
        </Table>
      )}
      <Group>
        <Button
          variant="subtle"
          size="xs"
          onClick={() => navigate("/staff")}
        >
          Show all staff
        </Button>
      </Group>
    </Stack>
  );
}
