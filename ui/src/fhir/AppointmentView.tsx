// SPDX-License-Identifier: Apache-2.0
import { useNavigate } from "react-router-dom";

import type { Column } from "./FhirTable";
import { FhirTable } from "./FhirTable";
import type { FhirResource } from "./useFhirSearch";
import { useFhirSearch } from "./useFhirSearch";

interface Participant {
  actor?: { reference?: string; display?: string };
  status?: string;
}

interface Appointment extends FhirResource {
  status?: string;
  start?: string;
  end?: string;
  participant?: Participant[];
}

const COLUMNS: Column<Appointment>[] = [
  { header: "Status", accessor: (a) => a.status ?? "—" },
  { header: "Start", accessor: (a) => a.start ?? "—" },
  { header: "End", accessor: (a) => a.end ?? "—" },
  {
    header: "Participants",
    accessor: (a) =>
      a.participant
        ?.map((p) => p.actor?.display ?? p.actor?.reference ?? "")
        .filter(Boolean)
        .join(", ") ?? "—",
  },
];

export function AppointmentView({ refreshKey }: { refreshKey?: number }) {
  const navigate = useNavigate();
  const { data, loading, error } = useFhirSearch<Appointment>("Appointment", undefined, refreshKey);
  return (
    <FhirTable
      data={data}
      columns={COLUMNS}
      loading={loading}
      error={error}
      onRowClick={(a) => a.id && navigate(`/ehr/appointment/${a.id}`)}
    />
  );
}
