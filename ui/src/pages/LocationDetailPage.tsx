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

import { useDataVersion } from "../context/SimContext";
import { ResourceLink } from "../fhir/ResourceLink";
import { useFhirRead } from "../fhir/useFhirRead";
import { useFhirSearchParams } from "../fhir/useFhirSearchParams";
import type { FhirResource } from "../fhir/useFhirSearch";

interface Location extends FhirResource {
  name?: string;
  status?: string;
  mode?: string;
  type?: { text?: string; coding?: { code?: string; display?: string }[] }[];
  physicalType?: { text?: string; coding?: { display?: string }[] };
  managingOrganization?: { reference?: string; display?: string };
  operationalStatus?: { code?: string; display?: string };
  extension?: {
    url?: string;
    valueInstant?: string;
  }[];
}

interface PractitionerRole extends FhirResource {
  practitioner?: { reference?: string; display?: string };
  code?: { text?: string; coding?: { display?: string }[] }[];
  specialty?: { text?: string; coding?: { display?: string }[] }[];
}

interface Appointment extends FhirResource {
  status?: string;
  start?: string;
  description?: string;
  serviceType?: { text?: string; coding?: { display?: string }[] }[];
  participant?: { actor?: { reference?: string; display?: string } }[];
}

const STATUS_COLORS: Record<string, string> = {
  active: "green",
  suspended: "yellow",
  inactive: "red",
};

function getStatusSince(loc: Location): string {
  const ext = loc.extension?.find(
    (e) =>
      e.url === "http://wardsim.dev/fhir/StructureDefinition/or-status-since",
  );
  if (!ext?.valueInstant) return "";
  const d = new Date(ext.valueInstant);
  if (isNaN(d.getTime())) return "";
  return d.toLocaleString("en-US", {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
}

function formatTime(iso?: string): string {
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

export function LocationDetailPage() {
  const { id } = useParams<{ id: string }>();
  const dv = useDataVersion();
  const {
    data: location,
    loading,
    error,
  } = useFhirRead<Location>("Location", id, dv);

  const { data: roles } = useFhirSearchParams<PractitionerRole>(
    "PractitionerRole",
    { location: `Location/${id}` },
    dv,
  );

  const { data: appointments } = useFhirSearchParams<Appointment>(
    "Appointment",
    { location: `Location/${id}`, _count: "50" },
    dv,
  );

  if (loading)
    return (
      <Stack gap="md">
        <Skeleton height={24} width={250} />
        <Skeleton height={150} />
        <Skeleton height={100} />
      </Stack>
    );
  if (error)
    return <Text c="red">Error loading location: {error.message}</Text>;
  if (!location) return <Text c="dimmed">Location not found</Text>;

  const typeName =
    location.type?.[0]?.text ??
    location.type?.[0]?.coding?.[0]?.display ??
    "—";
  const physType =
    location.physicalType?.text ??
    location.physicalType?.coding?.[0]?.display ??
    "—";
  const opStatus =
    location.operationalStatus?.display ??
    location.operationalStatus?.code;
  const since = getStatusSince(location);

  return (
    <Stack gap="md">
      <Group>
        <Title order={3}>{location.name ?? "Location"}</Title>
        <Badge
          size="lg"
          color={STATUS_COLORS[location.status ?? ""] ?? "gray"}
          variant="filled"
        >
          {location.status ?? "unknown"}
        </Badge>
      </Group>

      <Paper p="md" withBorder>
        <Stack gap="xs">
          <Group>
            <Text fw={600} w={160}>Type:</Text>
            <Text>{typeName}</Text>
          </Group>
          <Group>
            <Text fw={600} w={160}>Physical Type:</Text>
            <Text>{physType}</Text>
          </Group>
          <Group>
            <Text fw={600} w={160}>Organization:</Text>
            <ResourceLink
              reference={location.managingOrganization?.reference}
              display={location.managingOrganization?.display}
            />
          </Group>
          {opStatus && (
            <Group>
              <Text fw={600} w={160}>Operational Status:</Text>
              <Badge variant="light">{opStatus}</Badge>
              {since && (
                <Text size="xs" c="dimmed">since {since}</Text>
              )}
            </Group>
          )}
        </Stack>
      </Paper>

      {roles.length > 0 && (
        <>
          <Title order={5}>Assigned Practitioners</Title>
          <Table striped highlightOnHover>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Name</Table.Th>
                <Table.Th>Role</Table.Th>
                <Table.Th>Specialty</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {roles.map((r, i) => (
                <Table.Tr key={r.id ?? i}>
                  <Table.Td>
                    <ResourceLink
                      reference={r.practitioner?.reference}
                      display={r.practitioner?.display}
                    />
                  </Table.Td>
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
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </>
      )}

      {appointments.length > 0 && (
        <>
          <Title order={5}>Appointments</Title>
          <Table striped highlightOnHover>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Status</Table.Th>
                <Table.Th>Start</Table.Th>
                <Table.Th>Procedure</Table.Th>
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
                  <Table.Td>{formatTime(a.start)}</Table.Td>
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
