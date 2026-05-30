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
import type { FhirResource } from "../fhir/useFhirSearch";

interface Participant {
  actor?: { reference?: string; display?: string };
  type?: { text?: string; coding?: { display?: string; code?: string }[] }[];
  status?: string;
}

interface Appointment extends FhirResource {
  status?: string;
  start?: string;
  end?: string;
  description?: string;
  serviceType?: { text?: string; coding?: { display?: string }[] }[];
  participant?: Participant[];
}

const STATUS_COLORS: Record<string, string> = {
  booked: "blue",
  arrived: "teal",
  fulfilled: "green",
  cancelled: "red",
  noshow: "orange",
  proposed: "gray",
  pending: "yellow",
};

function getPatientRef(appt: Appointment): Participant | undefined {
  return appt.participant?.find((p) =>
    p.actor?.reference?.startsWith("Patient/"),
  );
}

function getLocationRef(appt: Appointment): Participant | undefined {
  return appt.participant?.find((p) =>
    p.actor?.reference?.startsWith("Location/"),
  );
}

function getCareTeam(appt: Appointment): Participant[] {
  return (
    appt.participant?.filter(
      (p) =>
        p.actor?.reference?.startsWith("Practitioner/") ||
        p.actor?.reference?.startsWith("PractitionerRole/"),
    ) ?? []
  );
}

function getDevices(appt: Appointment): Participant[] {
  return (
    appt.participant?.filter((p) =>
      p.actor?.reference?.startsWith("Device/"),
    ) ?? []
  );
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

function participantRole(p: Participant): string {
  return (
    p.type?.[0]?.text ??
    p.type?.[0]?.coding?.[0]?.display ??
    "—"
  );
}

export function AppointmentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const dv = useDataVersion();
  const {
    data: appt,
    loading,
    error,
  } = useFhirRead<Appointment>("Appointment", id, dv);

  if (loading)
    return (
      <Stack gap="md">
        <Skeleton height={24} width={250} />
        <Skeleton height={150} />
        <Skeleton height={100} />
      </Stack>
    );
  if (error)
    return <Text c="red">Error loading appointment: {error.message}</Text>;
  if (!appt) return <Text c="dimmed">Appointment not found</Text>;

  const patient = getPatientRef(appt);
  const location = getLocationRef(appt);
  const careTeam = getCareTeam(appt);
  const devices = getDevices(appt);

  return (
    <Stack gap="md">
      <Group>
        <Title order={3}>Appointment</Title>
        <Badge
          size="lg"
          color={STATUS_COLORS[appt.status ?? ""] ?? "gray"}
          variant="filled"
        >
          {appt.status ?? "unknown"}
        </Badge>
      </Group>

      <Paper p="md" withBorder>
        <Stack gap="xs">
          <Group>
            <Text fw={600} w={120}>
              Procedure:
            </Text>
            <Text>
              {appt.serviceType?.[0]?.text ??
                appt.serviceType?.[0]?.coding?.[0]?.display ??
                appt.description ??
                "—"}
            </Text>
          </Group>
          <Group>
            <Text fw={600} w={120}>
              Start:
            </Text>
            <Text>{formatTime(appt.start)}</Text>
          </Group>
          <Group>
            <Text fw={600} w={120}>
              End:
            </Text>
            <Text>{formatTime(appt.end)}</Text>
          </Group>
          <Group>
            <Text fw={600} w={120}>
              Patient:
            </Text>
            <ResourceLink
              reference={patient?.actor?.reference}
              display={patient?.actor?.display}
            />
          </Group>
          <Group>
            <Text fw={600} w={120}>
              Location:
            </Text>
            <ResourceLink
              reference={location?.actor?.reference}
              display={location?.actor?.display}
            />
          </Group>
        </Stack>
      </Paper>

      {careTeam.length > 0 && (
        <>
          <Title order={5}>Care Team</Title>
          <Table striped highlightOnHover>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Name</Table.Th>
                <Table.Th>Role</Table.Th>
                <Table.Th>Status</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {careTeam.map((p, i) => (
                <Table.Tr key={i}>
                  <Table.Td>
                    <ResourceLink
                      reference={p.actor?.reference}
                      display={p.actor?.display}
                    />
                  </Table.Td>
                  <Table.Td>{participantRole(p)}</Table.Td>
                  <Table.Td>
                    <Badge size="sm" variant="light">
                      {p.status ?? "—"}
                    </Badge>
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </>
      )}

      {devices.length > 0 && (
        <>
          <Title order={5}>Devices / Implants</Title>
          <Table striped highlightOnHover>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Device</Table.Th>
                <Table.Th>Status</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {devices.map((d, i) => (
                <Table.Tr key={i}>
                  <Table.Td>
                    {d.actor?.display ?? d.actor?.reference ?? "—"}
                  </Table.Td>
                  <Table.Td>
                    <Badge size="sm" variant="light">
                      {d.status ?? "—"}
                    </Badge>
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
