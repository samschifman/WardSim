// SPDX-License-Identifier: Apache-2.0
import { Group, Loader, Pagination, Stack, Table, Text, TextInput } from "@mantine/core";

import type { FhirResource } from "./useFhirSearch";

export interface Column<T> {
  header: string;
  accessor: (row: T) => string;
  sortKey?: string;
}

interface Props<T extends FhirResource> {
  data: T[];
  columns: Column<T>[];
  loading: boolean;
  error: Error | null;
  onRowClick?: (row: T) => void;
  searchValue?: string;
  onSearchChange?: (value: string) => void;
  searchPlaceholder?: string;
  sortField?: string;
  sortDir?: "asc" | "desc";
  onSort?: (field: string) => void;
  page?: number;
  totalPages?: number;
  onPageChange?: (page: number) => void;
}

export function FhirTable<T extends FhirResource>({
  data,
  columns,
  loading,
  error,
  onRowClick,
  searchValue,
  onSearchChange,
  searchPlaceholder,
  sortField,
  sortDir,
  onSort,
  page,
  totalPages,
  onPageChange,
}: Props<T>) {
  return (
    <Stack gap="sm">
      {onSearchChange && (
        <TextInput
          placeholder={searchPlaceholder ?? "Search…"}
          value={searchValue ?? ""}
          onChange={(e) => onSearchChange(e.currentTarget.value)}
          size="sm"
          style={{ maxWidth: 300 }}
        />
      )}

      {loading && data.length === 0 ? (
        <Loader size="sm" />
      ) : error ? (
        <Text c="red">Error: {error.message}</Text>
      ) : data.length === 0 ? (
        <Text c="dimmed">No resources found</Text>
      ) : (
        <Table striped highlightOnHover>
          <Table.Thead>
            <Table.Tr>
              {columns.map((col) => (
                <Table.Th
                  key={col.header}
                  onClick={col.sortKey && onSort ? () => onSort(col.sortKey!) : undefined}
                  style={col.sortKey && onSort ? { cursor: "pointer", userSelect: "none" } : undefined}
                >
                  <Group gap={4} wrap="nowrap">
                    {col.header}
                    {col.sortKey && sortField === col.sortKey && (
                      <Text size="xs" c="dimmed">
                        {sortDir === "asc" ? "▲" : "▼"}
                      </Text>
                    )}
                  </Group>
                </Table.Th>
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
      )}

      {totalPages != null && totalPages > 1 && onPageChange && (
        <Group justify="center">
          <Pagination
            total={totalPages}
            value={page ?? 1}
            onChange={onPageChange}
            size="sm"
          />
        </Group>
      )}
    </Stack>
  );
}
