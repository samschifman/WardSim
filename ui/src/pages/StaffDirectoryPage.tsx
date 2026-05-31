// SPDX-License-Identifier: Apache-2.0
import {
  Group,
  NativeSelect,
  Skeleton,
  Stack,
  Table,
  Text,
  TextInput,
  Title,
} from "@mantine/core";
import { useMemo, useState } from "react";

import { useLoadVersion } from "../context/SimContext";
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

type SortField = "name" | "role" | "specialty" | "location";

const MAX_VISIBLE_SHIFTS = 3;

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

function getRoleName(role: PractitionerRole): string {
  return (
    role.code?.[0]?.text ?? role.code?.[0]?.coding?.[0]?.display ?? "—"
  );
}

function getSpecialtyName(role: PractitionerRole): string {
  return (
    role.specialty?.[0]?.text ??
    role.specialty?.[0]?.coding?.[0]?.display ??
    "—"
  );
}

function getLocationName(role: PractitionerRole): string {
  return role.location?.[0]?.display ?? "—";
}

function getDisplayName(role: PractitionerRole): string {
  return role.practitioner?.display ?? "—";
}

export function StaffDirectoryPage() {
  const dv = useLoadVersion();
  const { data: roles, loading: rolesLoading } =
    useFhirSearch<PractitionerRole>("PractitionerRole", undefined, dv);
  const { data: schedules } = useFhirSearch<Schedule>("Schedule", undefined, dv);
  const { data: slots } = useFhirSearchParams<Slot>("Slot", {
    _count: "500",
  }, dv);

  const [search, setSearch] = useState("");
  const [roleFilter, setRoleFilter] = useState("");
  const [sortField, setSortField] = useState<SortField>("name");

  const schedulesByPractitioner = useMemo(() => {
    const map = new Map<string, Schedule[]>();
    for (const sched of schedules) {
      const practRef = practitionerIdFromSchedule(sched);
      if (practRef) {
        const existing = map.get(practRef) ?? [];
        existing.push(sched);
        map.set(practRef, existing);
      }
    }
    return map;
  }, [schedules]);

  const slotsBySchedule = useMemo(() => {
    const map = new Map<string, Slot[]>();
    for (const slot of slots) {
      const schedRef = slot.schedule?.reference;
      if (schedRef) {
        const existing = map.get(schedRef) ?? [];
        existing.push(slot);
        map.set(schedRef, existing);
      }
    }
    return map;
  }, [slots]);

  const getStaffSlots = useMemo(() => {
    return (practRef: string): Slot[] => {
      const scheds = schedulesByPractitioner.get(practRef) ?? [];
      const result: Slot[] = [];
      for (const sched of scheds) {
        const ref = `Schedule/${sched.id}`;
        result.push(...(slotsBySchedule.get(ref) ?? []));
      }
      return result;
    };
  }, [schedulesByPractitioner, slotsBySchedule]);

  const activeRoles = useMemo(
    () => roles.filter((r) => r.active !== false),
    [roles],
  );

  const allRoleNames = useMemo(() => {
    const names = new Set<string>();
    for (const role of activeRoles) {
      const name = getRoleName(role);
      if (name !== "—") names.add(name);
    }
    return Array.from(names).sort();
  }, [activeRoles]);

  const filteredAndSorted = useMemo(() => {
    const lowerSearch = search.toLowerCase();

    let filtered = activeRoles.filter((role) => {
      if (roleFilter && getRoleName(role) !== roleFilter) return false;
      if (lowerSearch) {
        const name = getDisplayName(role).toLowerCase();
        const roleName = getRoleName(role).toLowerCase();
        const specialty = getSpecialtyName(role).toLowerCase();
        const location = getLocationName(role).toLowerCase();
        if (
          !name.includes(lowerSearch) &&
          !roleName.includes(lowerSearch) &&
          !specialty.includes(lowerSearch) &&
          !location.includes(lowerSearch)
        ) {
          return false;
        }
      }
      return true;
    });

    filtered = filtered.slice().sort((a, b) => {
      let aVal: string;
      let bVal: string;
      switch (sortField) {
        case "name":
          aVal = getDisplayName(a);
          bVal = getDisplayName(b);
          break;
        case "role":
          aVal = getRoleName(a);
          bVal = getRoleName(b);
          break;
        case "specialty":
          aVal = getSpecialtyName(a);
          bVal = getSpecialtyName(b);
          break;
        case "location":
          aVal = getLocationName(a);
          bVal = getLocationName(b);
          break;
      }
      return aVal.localeCompare(bVal);
    });

    return filtered;
  }, [activeRoles, search, roleFilter, sortField]);

  if (rolesLoading)
    return (
      <Stack gap="md">
        <Skeleton height={24} width={200} />
        <Skeleton height={300} />
      </Stack>
    );

  return (
    <Stack gap="md">
      <Title order={2}>Staff Directory</Title>

      <Group gap="sm" wrap="wrap">
        <TextInput
          placeholder="Search by name, role, specialty, or location"
          value={search}
          onChange={(e) => setSearch(e.currentTarget.value)}
          size="sm"
          w={320}
        />
        <NativeSelect
          value={roleFilter}
          onChange={(e) => setRoleFilter(e.currentTarget.value)}
          size="sm"
          w={200}
          data={[
            { label: "All roles", value: "" },
            ...allRoleNames.map((n) => ({ label: n, value: n })),
          ]}
        />
        <NativeSelect
          value={sortField}
          onChange={(e) => setSortField(e.currentTarget.value as SortField)}
          size="sm"
          w={160}
          data={[
            { label: "Sort by name", value: "name" },
            { label: "Sort by role", value: "role" },
            { label: "Sort by specialty", value: "specialty" },
            { label: "Sort by location", value: "location" },
          ]}
        />
      </Group>

      {filteredAndSorted.length === 0 ? (
        <Text c="dimmed">
          {activeRoles.length === 0
            ? "No staff found"
            : "No staff match the current filters"}
        </Text>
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
            {filteredAndSorted.map((role, i) => {
              const practRef = role.practitioner?.reference ?? "";
              const roleRef = `PractitionerRole/${role.id}`;
              const staffSlots = getStaffSlots(practRef)
                .concat(getStaffSlots(roleRef))
                .sort((a, b) => {
                  const aTime = a.start ? new Date(a.start).getTime() : 0;
                  const bTime = b.start ? new Date(b.start).getTime() : 0;
                  return aTime - bTime;
                });

              const visibleSlots = staffSlots.slice(0, MAX_VISIBLE_SHIFTS);
              const remaining = staffSlots.length - MAX_VISIBLE_SHIFTS;

              return (
                <Table.Tr key={role.id ?? i}>
                  <Table.Td>
                    <ResourceLink
                      reference={role.practitioner?.reference}
                      display={role.practitioner?.display}
                    />
                  </Table.Td>
                  <Table.Td>{getRoleName(role)}</Table.Td>
                  <Table.Td>{getSpecialtyName(role)}</Table.Td>
                  <Table.Td>
                    <ResourceLink
                      reference={role.location?.[0]?.reference}
                      display={role.location?.[0]?.display}
                    />
                  </Table.Td>
                  <Table.Td>
                    {staffSlots.length === 0
                      ? "—"
                      : visibleSlots.map((slot, j) => {
                          const shiftType = getShiftType(slot);
                          const label = shiftType ? `${shiftType}: ` : "";
                          return (
                            <Text key={slot.id ?? j} size="sm">
                              {label}
                              {formatShiftTime(slot.start)} –{" "}
                              {formatShiftTime(slot.end)}
                            </Text>
                          );
                        })}
                    {remaining > 0 && (
                      <Text size="xs" c="dimmed">
                        +{remaining} more
                      </Text>
                    )}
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
