// SPDX-License-Identifier: Apache-2.0
import {
  Alert,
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

import { ResourceLink } from "../fhir/ResourceLink";
import { useFhirRead } from "../fhir/useFhirRead";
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

function formatName(p: Practitioner): string {
  const n = p.name?.[0];
  if (!n) return "Unknown";
  const prefix = n.prefix?.join(" ") ?? "";
  const name = `${n.given?.join(" ") ?? ""} ${n.family ?? ""}`.trim();
  return prefix ? `${prefix} ${name}` : name;
}

export function PractitionerDetailPage() {
  const { id } = useParams<{ id: string }>();
  const {
    data: practitioner,
    loading,
    error,
  } = useFhirRead<Practitioner>("Practitioner", id);

  const { data: roles } = useFhirSearchParams<PractitionerRole>(
    "PractitionerRole",
    { practitioner: `Practitioner/${id}` },
  );

  const { data: appointments } = useFhirSearchParams<Appointment>(
    "Appointment",
    { practitioner: `Practitioner/${id}` },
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

      <Paper p="md" withBorder>
        <Stack gap="xs">
          <Group>
            <Text fw={600} w={120}>
              Gender:
            </Text>
            <Text>{practitioner.gender ?? "—"}</Text>
          </Group>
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
                    {r.location?.[0]?.display ??
                      r.location?.[0]?.reference ??
                      "—"}
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </>
      )}

      <Alert variant="light" color="blue" title="Schedule">
        Schedule data available when simulation includes shift assignments
        (Phase C).
      </Alert>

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
