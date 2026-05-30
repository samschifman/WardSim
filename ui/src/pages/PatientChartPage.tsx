// SPDX-License-Identifier: Apache-2.0
import {
  Badge,
  Group,
  Paper,
  Skeleton,
  Stack,
  Table,
  Tabs,
  Text,
  Title,
} from "@mantine/core";
import { useParams } from "react-router-dom";

import { useDataVersion } from "../context/SimContext";
import { ResourceLink } from "../fhir/ResourceLink";
import { useFhirRead } from "../fhir/useFhirRead";
import { useFhirSearchParams } from "../fhir/useFhirSearchParams";
import type { FhirResource } from "../fhir/useFhirSearch";

interface HumanName {
  given?: string[];
  family?: string;
  use?: string;
}

interface Patient extends FhirResource {
  name?: HumanName[];
  gender?: string;
  birthDate?: string;
  identifier?: { system?: string; value?: string }[];
  maritalStatus?: { text?: string };
}

interface Condition extends FhirResource {
  code?: { text?: string; coding?: { display?: string; code?: string }[] };
  clinicalStatus?: { coding?: { code?: string }[] };
  onsetDateTime?: string;
}

interface Observation extends FhirResource {
  code?: { text?: string; coding?: { display?: string }[] };
  valueQuantity?: { value?: number; unit?: string };
  valueString?: string;
  effectiveDateTime?: string;
  category?: { coding?: { code?: string }[] }[];
}

interface Appointment extends FhirResource {
  status?: string;
  start?: string;
  end?: string;
  description?: string;
  serviceType?: { text?: string; coding?: { display?: string }[] }[];
}

interface Device extends FhirResource {
  type?: { text?: string; coding?: { display?: string }[] };
  status?: string;
  manufacturer?: string;
}

function formatName(patient: Patient): string {
  const n = patient.name?.[0];
  if (!n) return "Unknown";
  return `${n.given?.join(" ") ?? ""} ${n.family ?? ""}`.trim();
}

function formatAge(birthDate?: string): string {
  if (!birthDate) return "";
  const diff = Date.now() - new Date(birthDate).getTime();
  return `${Math.floor(diff / 31557600000)}y`;
}

function getMrn(patient: Patient): string {
  return patient.identifier?.[0]?.value ?? "—";
}

function PatientBanner({ patient }: { patient: Patient }) {
  return (
    <Paper p="sm" withBorder bg="var(--mantine-color-blue-0)">
      <Group gap="lg" align="flex-start">
        <div>
          <Text fw={700} size="lg">
            {formatName(patient)}
          </Text>
          <Text size="xs" c="var(--mantine-color-gray-7)">
            MRN: {getMrn(patient)}
          </Text>
        </div>
        <div>
          <Text size="sm">DOB: {patient.birthDate ?? "—"}</Text>
          <Text size="xs" c="var(--mantine-color-gray-7)">
            Gender: {patient.gender ?? "—"}
          </Text>
        </div>
        <Text size="sm">Age: {formatAge(patient.birthDate)}</Text>
      </Group>
    </Paper>
  );
}

function ConditionsTab({ patientId }: { patientId: string }) {
  const { data, loading } = useFhirSearchParams<Condition>("Condition", {
    patient: `Patient/${patientId}`,
  });

  if (loading) return <Skeleton height={100} />;
  if (data.length === 0) return <Text c="dimmed">No conditions recorded</Text>;

  return (
    <Table striped highlightOnHover>
      <Table.Thead>
        <Table.Tr>
          <Table.Th>Condition</Table.Th>
          <Table.Th>Status</Table.Th>
          <Table.Th>Onset</Table.Th>
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {data.map((c, i) => (
          <Table.Tr key={c.id ?? i}>
            <Table.Td>
              {c.code?.text ??
                c.code?.coding?.[0]?.display ??
                "—"}
            </Table.Td>
            <Table.Td>
              <Badge size="sm" variant="light">
                {c.clinicalStatus?.coding?.[0]?.code ?? "—"}
              </Badge>
            </Table.Td>
            <Table.Td>{c.onsetDateTime ?? "—"}</Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}

function ObservationsTab({
  patientId,
  category,
}: {
  patientId: string;
  category: string;
}) {
  const { data, loading } = useFhirSearchParams<Observation>("Observation", {
    patient: `Patient/${patientId}`,
    category,
  });

  if (loading) return <Skeleton height={100} />;
  if (data.length === 0) return <Text c="dimmed">No observations found</Text>;

  return (
    <Table striped highlightOnHover>
      <Table.Thead>
        <Table.Tr>
          <Table.Th>Observation</Table.Th>
          <Table.Th>Value</Table.Th>
          <Table.Th>Date</Table.Th>
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {data.map((o, i) => (
          <Table.Tr key={o.id ?? i}>
            <Table.Td>
              {o.code?.text ?? o.code?.coding?.[0]?.display ?? "—"}
            </Table.Td>
            <Table.Td>
              {o.valueQuantity
                ? `${o.valueQuantity.value} ${o.valueQuantity.unit ?? ""}`
                : o.valueString ?? "—"}
            </Table.Td>
            <Table.Td>{o.effectiveDateTime ?? "—"}</Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}

function AppointmentsTab({ patientId }: { patientId: string }) {
  const { data, loading } = useFhirSearchParams<Appointment>("Appointment", {
    patient: `Patient/${patientId}`,
  });

  if (loading) return <Skeleton height={100} />;
  if (data.length === 0)
    return <Text c="dimmed">No appointments found</Text>;

  return (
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
        {data.map((a, i) => (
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
  );
}

function DevicesTab({ patientId }: { patientId: string }) {
  const { data, loading } = useFhirSearchParams<Device>("Device", {
    patient: `Patient/${patientId}`,
  });

  if (loading) return <Skeleton height={100} />;
  if (data.length === 0) return <Text c="dimmed">No devices found</Text>;

  return (
    <Table striped highlightOnHover>
      <Table.Thead>
        <Table.Tr>
          <Table.Th>Type</Table.Th>
          <Table.Th>Status</Table.Th>
          <Table.Th>Manufacturer</Table.Th>
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {data.map((d, i) => (
          <Table.Tr key={d.id ?? i}>
            <Table.Td>
              {d.type?.text ?? d.type?.coding?.[0]?.display ?? "—"}
            </Table.Td>
            <Table.Td>{d.status ?? "—"}</Table.Td>
            <Table.Td>{d.manufacturer ?? "—"}</Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}

export function PatientChartPage() {
  const { id } = useParams<{ id: string }>();
  const dv = useDataVersion();
  const { data: patient, loading, error } = useFhirRead<Patient>("Patient", id, dv);

  if (loading)
    return (
      <Stack gap="md">
        <Skeleton height={20} width={200} />
        <Skeleton height={70} />
        <Skeleton height={30} width={400} />
        <Skeleton height={200} />
      </Stack>
    );
  if (error)
    return (
      <Text c="red">
        Error loading patient: {error.message}
      </Text>
    );
  if (!patient) return <Text c="dimmed">Patient not found</Text>;

  return (
    <Stack gap="md">
      <Title order={3}>Patient Chart</Title>
      <PatientBanner patient={patient} />
      <Tabs defaultValue="summary">
        <Tabs.List>
          <Tabs.Tab value="summary">Summary</Tabs.Tab>
          <Tabs.Tab value="conditions">Conditions</Tabs.Tab>
          <Tabs.Tab value="vitals">Vitals</Tabs.Tab>
          <Tabs.Tab value="labs">Lab Results</Tabs.Tab>
          <Tabs.Tab value="appointments">Appointments</Tabs.Tab>
          <Tabs.Tab value="devices">Devices</Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="summary" pt="md">
          <Stack gap="md">
            <Title order={5}>Active Conditions</Title>
            <ConditionsTab patientId={id!} />
            <Title order={5}>Upcoming Appointments</Title>
            <AppointmentsTab patientId={id!} />
          </Stack>
        </Tabs.Panel>
        <Tabs.Panel value="conditions" pt="md">
          <ConditionsTab patientId={id!} />
        </Tabs.Panel>
        <Tabs.Panel value="vitals" pt="md">
          <ObservationsTab patientId={id!} category="vital-signs" />
        </Tabs.Panel>
        <Tabs.Panel value="labs" pt="md">
          <ObservationsTab patientId={id!} category="laboratory" />
        </Tabs.Panel>
        <Tabs.Panel value="appointments" pt="md">
          <AppointmentsTab patientId={id!} />
        </Tabs.Panel>
        <Tabs.Panel value="devices" pt="md">
          <DevicesTab patientId={id!} />
        </Tabs.Panel>
      </Tabs>
    </Stack>
  );
}
