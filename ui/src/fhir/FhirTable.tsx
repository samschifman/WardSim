// SPDX-License-Identifier: Apache-2.0
import { Loader, Table, Text } from "@mantine/core";

import type { FhirResource } from "./useFhirSearch";

export interface Column<T> {
  header: string;
  accessor: (row: T) => string;
}

interface Props<T extends FhirResource> {
  data: T[];
  columns: Column<T>[];
  loading: boolean;
  error: Error | null;
  onRowClick?: (row: T) => void;
}

export function FhirTable<T extends FhirResource>({
  data,
  columns,
  loading,
  error,
  onRowClick,
}: Props<T>) {
  if (loading) return <Loader size="sm" />;
  if (error) return <Text c="red">Error: {error.message}</Text>;
  if (data.length === 0) return <Text c="dimmed">No resources found</Text>;

  return (
    <Table striped highlightOnHover>
      <Table.Thead>
        <Table.Tr>
          {columns.map((col) => (
            <Table.Th key={col.header}>{col.header}</Table.Th>
          ))}
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {data.map((row, i) => (
          <Table.Tr
            key={row.id ?? i}
            onClick={onRowClick ? () => onRowClick(row) : undefined}
            style={onRowClick ? { cursor: "pointer" } : undefined}
          >
            {columns.map((col) => (
              <Table.Td key={col.header}>{col.accessor(row)}</Table.Td>
            ))}
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}
