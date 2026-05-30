// SPDX-License-Identifier: Apache-2.0
import { useNavigate } from "react-router-dom";

import type { Column } from "./FhirTable";
import { FhirTable } from "./FhirTable";
import type { FhirResource } from "./useFhirSearch";
import { useFhirSearch } from "./useFhirSearch";

interface Location extends FhirResource {
  name?: string;
  status?: string;
  type?: { text?: string; coding?: { display?: string }[] }[];
  managingOrganization?: { display?: string };
}

const COLUMNS: Column<Location>[] = [
  { header: "Name", accessor: (l) => l.name ?? "—" },
  {
    header: "Type",
    accessor: (l) =>
      l.type?.[0]?.text ??
      l.type?.[0]?.coding?.[0]?.display ??
      "—",
  },
  { header: "Status", accessor: (l) => l.status ?? "—" },
  {
    header: "Organization",
    accessor: (l) => l.managingOrganization?.display ?? "—",
  },
];

export function LocationView({ refreshKey }: { refreshKey?: number }) {
  const navigate = useNavigate();
  const { data, loading, error } = useFhirSearch<Location>(
    "Location",
    undefined,
    refreshKey,
  );
  return (
    <FhirTable
      data={data}
      columns={COLUMNS}
      loading={loading}
      error={error}
      onRowClick={(l) => l.id && navigate(`/ehr/location/${l.id}`)}
    />
  );
}
