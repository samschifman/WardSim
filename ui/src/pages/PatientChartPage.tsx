// SPDX-License-Identifier: Apache-2.0
import { Skeleton, Stack, Tabs, Text, Title } from "@mantine/core";
import { useParams } from "react-router-dom";

import { useDataVersion } from "../context/SimContext";
import { useFhirRead } from "../fhir/useFhirRead";
import { AllergiesSection } from "./chart/AllergiesSection";
import { AppointmentsSection } from "./chart/AppointmentsSection";
import { ChartSummary } from "./chart/ChartSummary";
import { ConditionsSection } from "./chart/ConditionsSection";
import { DevicesSection } from "./chart/DevicesSection";
import { ImmunizationsSection } from "./chart/ImmunizationsSection";
import { LabsSection } from "./chart/LabsSection";
import { MedicationsSection } from "./chart/MedicationsSection";
import { PatientBanner } from "./chart/PatientBanner";
import { ProceduresSection } from "./chart/ProceduresSection";
import type { Patient } from "./chart/types";
import { VitalsSection } from "./chart/VitalsSection";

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
        <Tabs.List style={{ flexWrap: "wrap" }}>
          <Tabs.Tab value="summary">Summary</Tabs.Tab>
          <Tabs.Tab value="allergies">Allergies</Tabs.Tab>
          <Tabs.Tab value="problems">Problems</Tabs.Tab>
          <Tabs.Tab value="medications">Medications</Tabs.Tab>
          <Tabs.Tab value="immunizations">Immunizations</Tabs.Tab>
          <Tabs.Tab value="vitals">Vitals</Tabs.Tab>
          <Tabs.Tab value="labs">Labs</Tabs.Tab>
          <Tabs.Tab value="procedures">Procedures</Tabs.Tab>
          <Tabs.Tab value="appointments">Appointments</Tabs.Tab>
          <Tabs.Tab value="devices">Devices</Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="summary" pt="md">
          <ChartSummary patientId={id!} />
        </Tabs.Panel>
        <Tabs.Panel value="allergies" pt="md">
          <AllergiesSection patientId={id!} />
        </Tabs.Panel>
        <Tabs.Panel value="problems" pt="md">
          <ConditionsSection patientId={id!} />
        </Tabs.Panel>
        <Tabs.Panel value="medications" pt="md">
          <MedicationsSection patientId={id!} />
        </Tabs.Panel>
        <Tabs.Panel value="immunizations" pt="md">
          <ImmunizationsSection patientId={id!} />
        </Tabs.Panel>
        <Tabs.Panel value="vitals" pt="md">
          <VitalsSection patientId={id!} />
        </Tabs.Panel>
        <Tabs.Panel value="labs" pt="md">
          <LabsSection patientId={id!} />
        </Tabs.Panel>
        <Tabs.Panel value="procedures" pt="md">
          <ProceduresSection patientId={id!} />
        </Tabs.Panel>
        <Tabs.Panel value="appointments" pt="md">
          <AppointmentsSection patientId={id!} />
        </Tabs.Panel>
        <Tabs.Panel value="devices" pt="md">
          <DevicesSection patientId={id!} />
        </Tabs.Panel>
      </Tabs>
    </Stack>
  );
}
