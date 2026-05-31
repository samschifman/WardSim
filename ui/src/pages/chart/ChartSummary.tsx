// SPDX-License-Identifier: Apache-2.0
import { Badge, Group, Paper, SimpleGrid, Skeleton, Stack, Text, Title } from "@mantine/core";

import { useLoadVersion } from "../../context/SimContext";
import { useFhirSearchParams } from "../../fhir/useFhirSearchParams";
import type {
  AllergyIntolerance,
  Appointment,
  Condition,
  Immunization,
  MedicationRequest,
  Observation,
  Procedure,
} from "./types";
import { getCodeDisplay } from "./types";

const NKDA_CODE = "716186003";

function SummaryCard({
  title,
  children,
  loading,
}: {
  title: string;
  children: React.ReactNode;
  loading?: boolean;
}) {
  return (
    <Paper p="sm" withBorder>
      <Title order={6} mb="xs">
        {title}
      </Title>
      {loading ? <Skeleton height={60} /> : children}
    </Paper>
  );
}

function EmptyState({ message }: { message: string }) {
  return (
    <Text size="sm" c="dimmed" fs="italic">
      {message}
    </Text>
  );
}

function AllergiesSummary({ patientId }: { patientId: string }) {
  const dv = useLoadVersion();
  const { data, loading } = useFhirSearchParams<AllergyIntolerance>(
    "AllergyIntolerance",
    { patient: `Patient/${patientId}` },
    dv,
  );

  const isNkda = data.some((a) => a.code?.coding?.[0]?.code === NKDA_CODE);

  return (
    <SummaryCard title="Allergies" loading={loading}>
      {data.length === 0 ? (
        <EmptyState message="No known allergies" />
      ) : isNkda ? (
        <Badge color="green" variant="filled" size="sm">NKDA</Badge>
      ) : (
        <Group gap={4} wrap="wrap">
          {data.slice(0, 5).map((a, i) => (
            <Badge
              key={a.id ?? i}
              size="sm"
              variant="light"
              color={a.criticality === "high" ? "red" : "orange"}
            >
              {a.code?.text ?? a.code?.coding?.[0]?.display ?? "—"}
            </Badge>
          ))}
        </Group>
      )}
    </SummaryCard>
  );
}

function ProblemsSummary({ patientId }: { patientId: string }) {
  const dv = useLoadVersion();
  const { data, loading } = useFhirSearchParams<Condition>(
    "Condition",
    { patient: `Patient/${patientId}` },
    dv,
  );

  return (
    <SummaryCard title="Problems" loading={loading}>
      {data.length === 0 ? (
        <EmptyState message="No known problems" />
      ) : (
        <Stack gap={2}>
          {data.slice(0, 5).map((c, i) => (
            <Group key={c.id ?? i} gap="xs">
              <Text size="sm">{getCodeDisplay(c)}</Text>
              <Badge size="xs" variant="light">
                {c.clinicalStatus?.coding?.[0]?.code ?? "—"}
              </Badge>
            </Group>
          ))}
        </Stack>
      )}
    </SummaryCard>
  );
}

function MedicationsSummary({ patientId }: { patientId: string }) {
  const dv = useLoadVersion();
  const { data, loading } = useFhirSearchParams<MedicationRequest>(
    "MedicationRequest",
    { patient: `Patient/${patientId}` },
    dv,
  );

  return (
    <SummaryCard title="Medications" loading={loading}>
      {data.length === 0 ? (
        <EmptyState message="No known medications" />
      ) : (
        <Stack gap={2}>
          {data.slice(0, 5).map((m, i) => (
            <Text key={m.id ?? i} size="sm">
              {m.medicationCodeableConcept?.text ??
                m.medicationCodeableConcept?.coding?.[0]?.display ??
                "—"}
            </Text>
          ))}
        </Stack>
      )}
    </SummaryCard>
  );
}

function ImmunizationsSummary({ patientId }: { patientId: string }) {
  const dv = useLoadVersion();
  const { data, loading } = useFhirSearchParams<Immunization>(
    "Immunization",
    { patient: `Patient/${patientId}` },
    dv,
  );

  return (
    <SummaryCard title="Immunizations" loading={loading}>
      {data.length === 0 ? (
        <EmptyState message="No immunizations recorded" />
      ) : (
        <Stack gap={2}>
          {data.slice(0, 5).map((im, i) => (
            <Group key={im.id ?? i} gap="xs">
              <Text size="sm">
                {im.vaccineCode?.text ??
                  im.vaccineCode?.coding?.[0]?.display ??
                  "—"}
              </Text>
              <Text size="xs" c="dimmed">
                {im.occurrenceDateTime ?? ""}
              </Text>
            </Group>
          ))}
        </Stack>
      )}
    </SummaryCard>
  );
}

function VitalsSummary({ patientId }: { patientId: string }) {
  const dv = useLoadVersion();
  const { data, loading } = useFhirSearchParams<Observation>(
    "Observation",
    { patient: `Patient/${patientId}`, category: "vital-signs" },
    dv,
  );

  return (
    <SummaryCard title="Vitals" loading={loading}>
      {data.length === 0 ? (
        <EmptyState message="No vitals recorded" />
      ) : (
        <Stack gap={2}>
          {data.slice(0, 5).map((o, i) => {
            const rawName = o.code?.text ?? o.code?.coding?.[0]?.display ?? "—";
            const name = rawName.toLowerCase().includes("blood pressure") ? "Blood pressure" : rawName;
            let value = "—";
            if (o.valueQuantity) {
              value = `${o.valueQuantity.value} ${o.valueQuantity.unit ?? ""}`.trim();
            } else if (o.component && o.component.length > 0) {
              value = o.component
                .map((c) => `${c.valueQuantity?.value ?? "—"}`)
                .join("/");
              const unit = o.component[0]?.valueQuantity?.unit;
              if (unit) value += ` ${unit}`;
            }
            return (
              <Text key={o.id ?? i} size="sm">
                {name}: <strong>{value}</strong>
              </Text>
            );
          })}
        </Stack>
      )}
    </SummaryCard>
  );
}

function LabsSummary({ patientId }: { patientId: string }) {
  const dv = useLoadVersion();
  const { data, loading } = useFhirSearchParams<Observation>(
    "Observation",
    { patient: `Patient/${patientId}`, category: "laboratory" },
    dv,
  );

  return (
    <SummaryCard title="Lab Results" loading={loading}>
      {data.length === 0 ? (
        <EmptyState message="No lab results" />
      ) : (
        <Stack gap={2}>
          {data.slice(0, 5).map((o, i) => {
            const name = o.code?.text ?? o.code?.coding?.[0]?.display ?? "—";
            const value = o.valueQuantity
              ? `${o.valueQuantity.value} ${o.valueQuantity.unit ?? ""}`.trim()
              : "—";
            return (
              <Text key={o.id ?? i} size="sm">
                {name}: <strong>{value}</strong>
              </Text>
            );
          })}
        </Stack>
      )}
    </SummaryCard>
  );
}

function ProceduresSummary({ patientId }: { patientId: string }) {
  const dv = useLoadVersion();
  const { data, loading } = useFhirSearchParams<Procedure>(
    "Procedure",
    { patient: `Patient/${patientId}` },
    dv,
  );

  return (
    <SummaryCard title="Past Procedures" loading={loading}>
      {data.length === 0 ? (
        <EmptyState message="No past procedures" />
      ) : (
        <Stack gap={2}>
          {data.slice(0, 5).map((p, i) => (
            <Group key={p.id ?? i} gap="xs">
              <Text size="sm">{getCodeDisplay(p)}</Text>
              <Text size="xs" c="dimmed">
                {p.performedDateTime ?? p.performedPeriod?.start ?? ""}
              </Text>
            </Group>
          ))}
        </Stack>
      )}
    </SummaryCard>
  );
}

function AppointmentsSummary({ patientId }: { patientId: string }) {
  const dv = useLoadVersion();
  const { data, loading } = useFhirSearchParams<Appointment>(
    "Appointment",
    { patient: `Patient/${patientId}` },
    dv,
  );

  return (
    <SummaryCard title="Appointments" loading={loading}>
      {data.length === 0 ? (
        <EmptyState message="No appointments" />
      ) : (
        <Stack gap={2}>
          {data.slice(0, 5).map((a, i) => (
            <Group key={a.id ?? i} gap="xs">
              <Badge size="xs" variant="light">
                {a.status ?? "—"}
              </Badge>
              <Text size="sm">
                {a.serviceType?.[0]?.text ??
                  a.serviceType?.[0]?.coding?.[0]?.display ??
                  "—"}
              </Text>
              <Text size="xs" c="dimmed">
                {a.start ?? ""}
              </Text>
            </Group>
          ))}
        </Stack>
      )}
    </SummaryCard>
  );
}

export function ChartSummary({ patientId }: { patientId: string }) {
  return (
    <SimpleGrid cols={{ base: 1, sm: 2 }} spacing="md">
      <AllergiesSummary patientId={patientId} />
      <VitalsSummary patientId={patientId} />
      <ProblemsSummary patientId={patientId} />
      <LabsSummary patientId={patientId} />
      <MedicationsSummary patientId={patientId} />
      <ProceduresSummary patientId={patientId} />
      <ImmunizationsSummary patientId={patientId} />
      <AppointmentsSummary patientId={patientId} />
    </SimpleGrid>
  );
}
