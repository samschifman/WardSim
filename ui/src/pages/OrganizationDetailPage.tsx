// SPDX-License-Identifier: Apache-2.0
import {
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
import { useFhirSearchParams } from "../fhir/useFhirSearchParams";
import type { FhirResource } from "../fhir/useFhirSearch";

interface Organization extends FhirResource {
  name?: string;
  type?: { text?: string; coding?: { display?: string }[] }[];
  telecom?: { system?: string; value?: string; use?: string }[];
}

interface Location extends FhirResource {
  name?: string;
  status?: string;
  type?: { text?: string; coding?: { display?: string }[] }[];
}

export function OrganizationDetailPage() {
  const { id } = useParams<{ id: string }>();
  const dv = useLoadVersion();
  const {
    data: org,
    loading,
    error,
  } = useFhirRead<Organization>("Organization", id, dv);

  const { data: locations } = useFhirSearchParams<Location>("Location", {
    organization: `Organization/${id}`,
  }, dv);

  if (loading)
    return (
      <Stack gap="md">
        <Skeleton height={24} width={250} />
        <Skeleton height={120} />
      </Stack>
    );
  if (error)
    return <Text c="red">Error loading organization: {error.message}</Text>;
  if (!org) return <Text c="dimmed">Organization not found</Text>;

  const typeName =
    org.type?.[0]?.text ??
    org.type?.[0]?.coding?.[0]?.display ??
    "—";

  return (
    <Stack gap="md">
      <Title order={3}>{org.name ?? "Organization"}</Title>

      <Paper p="md" withBorder>
        <Stack gap="xs">
          <Group>
            <Text fw={600} w={120}>Type:</Text>
            <Text>{typeName}</Text>
          </Group>
          {org.telecom?.map((t, i) => (
            <Group key={i}>
              <Text fw={600} w={120}>
                {t.system ?? "Contact"}:
              </Text>
              <Text>
                {t.value ?? "—"} {t.use ? `(${t.use})` : ""}
              </Text>
            </Group>
          ))}
        </Stack>
      </Paper>

      {locations.length > 0 && (
        <>
          <Title order={5}>Locations</Title>
          <Table striped highlightOnHover>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Name</Table.Th>
                <Table.Th>Type</Table.Th>
                <Table.Th>Status</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {locations.map((l, i) => (
                <Table.Tr key={l.id ?? i}>
                  <Table.Td>
                    <ResourceLink
                      reference={`Location/${l.id}`}
                      display={l.name}
                    />
                  </Table.Td>
                  <Table.Td>
                    {l.type?.[0]?.text ??
                      l.type?.[0]?.coding?.[0]?.display ??
                      "—"}
                  </Table.Td>
                  <Table.Td>{l.status ?? "—"}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </>
      )}
    </Stack>
  );
}
