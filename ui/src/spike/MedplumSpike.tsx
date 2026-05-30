// SPDX-License-Identifier: Apache-2.0
import { MedplumClient } from "@medplum/core";
import { MedplumProvider, ResourceTable } from "@medplum/react";
import { useMemo } from "react";

export function MedplumSpike() {
  const client = useMemo(
    () =>
      new MedplumClient({
        baseUrl: window.location.origin,
        fhirUrlPath: "/fhir/",
      }),
    [],
  );

  return (
    <MedplumProvider medplum={client}>
      <h1>WardSim — Medplum Adapter Spike</h1>
      <p>
        If the tables below show Patient and Appointment data from HAPI FHIR,
        the spike is a GO.
      </p>

      <h2>Patients</h2>
      <ResourceTable resourceType="Patient" />

      <h2>Appointments</h2>
      <ResourceTable resourceType="Appointment" />
    </MedplumProvider>
  );
}
