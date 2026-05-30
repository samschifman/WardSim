// SPDX-License-Identifier: Apache-2.0
import type { Column } from "./FhirTable";
import { FhirTable } from "./FhirTable";
import type { FhirResource } from "./useFhirSearch";
import { useFhirSearch } from "./useFhirSearch";

interface Device extends FhirResource {
  type?: { text?: string; coding?: { display?: string }[] };
  status?: string;
  deviceName?: { name: string }[];
}

const COLUMNS: Column<Device>[] = [
  {
    header: "Type",
    accessor: (d) =>
      d.type?.text ?? d.type?.coding?.[0]?.display ?? "—",
  },
  { header: "Status", accessor: (d) => d.status ?? "—" },
  {
    header: "Device Name",
    accessor: (d) => d.deviceName?.[0]?.name ?? "—",
  },
];

export function DeviceView({ refreshKey }: { refreshKey?: number }) {
  const { data, loading, error } = useFhirSearch<Device>("Device", undefined, refreshKey);
  return <FhirTable data={data} columns={COLUMNS} loading={loading} error={error} />;
}
