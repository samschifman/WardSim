// SPDX-License-Identifier: Apache-2.0
import { Skeleton, Stack, Table, Text, Title } from "@mantine/core";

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
  return ext?.valueCoding?.display ?? ext?.valueCoding?.code ?? "";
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

export function StaffDirectoryPage() {
  const { data: roles, loading: rolesLoading } =
    useFhirSearch<PractitionerRole>("PractitionerRole");
  const { data: schedules } = useFhirSearch<Schedule>("Schedule");
  const { data: slots } = useFhirSearchParams<Slot>("Slot", {
    _count: "200",
  });

  if (rolesLoading)
    return (
      <Stack gap="md">
        <Skeleton height={24} width={200} />
        <Skeleton height={300} />
      </Stack>
    );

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

  return (
    <Stack gap="md">
      <Title order={2}>Staff Directory</Title>
      {activeRoles.length === 0 ? (
        <Text c="dimmed">No staff found</Text>
      ) : (
        <Table striped highlightOnHover>
          <Table.Thead>
            <Table.Tr>
              <Table.Th>Name</Table.Th>
              <Table.Th>Role</Table.Th>
              <Table.Th>Specialty</Table.Th>
              <Table.Th>Location</Table.Th>
              <Table.Th>Shifts</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {activeRoles.map((role, i) => {
              const practRef = role.practitioner?.reference ?? "";
              const roleRef = `PractitionerRole/${role.id}`;
              const staffSlots = getStaffSlots(practRef).concat(
                getStaffSlots(roleRef),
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
                    <ResourceLink
                      reference={role.location?.[0]?.reference}
                      display={role.location?.[0]?.display}
                    />
                  </Table.Td>
                  <Table.Td>
                    {staffSlots.length === 0
                      ? "—"
                      : staffSlots.map((slot, j) => {
                          const shiftType = getShiftType(slot);
                          const label = shiftType
                            ? `${shiftType}: `
                            : "";
                          return (
                            <Text key={slot.id ?? j} size="sm">
                              {label}
                              {formatShiftTime(slot.start)} –{" "}
                              {formatShiftTime(slot.end)}
                            </Text>
                          );
                        })}
                  </Table.Td>
                </Table.Tr>
              );
            })}
          </Table.Tbody>
        </Table>
      )}
    </Stack>
  );
}
