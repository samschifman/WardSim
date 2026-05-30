// SPDX-License-Identifier: Apache-2.0
import { useNavigate } from "react-router-dom";

import type { Column } from "./FhirTable";
import { FhirTable } from "./FhirTable";
import type { FhirResource } from "./useFhirSearch";
import { useFhirSearch } from "./useFhirSearch";

interface Patient extends FhirResource {
  name?: { given?: string[]; family?: string }[];
  gender?: string;
  birthDate?: string;
  identifier?: { system?: string; value?: string }[];
}

const COLUMNS: Column<Patient>[] = [
  {
    header: "Name",
    accessor: (p) => {
      const n = p.name?.[0];
      return n ? `${n.given?.join(" ") ?? ""} ${n.family ?? ""}`.trim() : "—";
    },
  },
  { header: "Gender", accessor: (p) => p.gender ?? "—" },
  { header: "Birth Date", accessor: (p) => p.birthDate ?? "—" },
  {
    header: "Identifier",
    accessor: (p) => p.identifier?.[0]?.value ?? "—",
  },
];

export function PatientView({ refreshKey }: { refreshKey?: number }) {
  const navigate = useNavigate();
  const { data, loading, error } = useFhirSearch<Patient>("Patient", undefined, refreshKey);
  return (
    <FhirTable
      data={data}
      columns={COLUMNS}
      loading={loading}
      error={error}
      onRowClick={(p) => p.id && navigate(`/ehr/patient/${p.id}`)}
    />
  );
}
