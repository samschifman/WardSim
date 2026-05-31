// SPDX-License-Identifier: Apache-2.0
import { useCallback, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import type { Column } from "./FhirTable";
import { FhirTable } from "./FhirTable";
import type { FhirResource } from "./useFhirSearch";
import { useFhirSearchParams } from "./useFhirSearchParams";

interface Location extends FhirResource {
  name?: string;
  status?: string;
  type?: { text?: string; coding?: { display?: string }[] }[];
  managingOrganization?: { display?: string };
}

const PAGE_SIZE = 20;

const COLUMNS: Column<Location>[] = [
  { header: "Name", sortKey: "name", accessor: (l) => l.name ?? "—" },
  {
    header: "Type",
    accessor: (l) =>
      l.type?.[0]?.text ??
      l.type?.[0]?.coding?.[0]?.display ??
      "—",
  },
  { header: "Status", sortKey: "status", accessor: (l) => l.status ?? "—" },
  {
    header: "Organization",
    accessor: (l) => l.managingOrganization?.display ?? "—",
  },
];

export function LocationView({ refreshKey }: { refreshKey?: number }) {
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [sortField, setSortField] = useState("name");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("asc");
  const [page, setPage] = useState(1);
  const debounceRef = useRef<ReturnType<typeof setTimeout>>();

  const handleSearch = useCallback((value: string) => {
    setSearch(value);
    clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      setDebouncedSearch(value);
      setPage(1);
    }, 300);
  }, []);

  const handleSort = useCallback((field: string) => {
    setSortField((prev) => {
      if (prev === field) {
        setSortDir((d) => (d === "asc" ? "desc" : "asc"));
        return prev;
      }
      setSortDir("asc");
      return field;
    });
    setPage(1);
  }, []);

  const params = useMemo(() => {
    const p: Record<string, string> = { _count: String(PAGE_SIZE), _total: "accurate" };
    if (page > 1) p._offset = String((page - 1) * PAGE_SIZE);
    p._sort = sortDir === "desc" ? `-${sortField}` : sortField;
    if (debouncedSearch) p["name:contains"] = debouncedSearch;
    return p;
  }, [debouncedSearch, sortField, sortDir, page]);

  const { data, loading, error, total } = useFhirSearchParams<Location>("Location", params, refreshKey);
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <FhirTable
      data={data}
      columns={COLUMNS}
      loading={loading}
      error={error}
      onRowClick={(l) => l.id && navigate(`/ehr/location/${l.id}`)}
      searchValue={search}
      onSearchChange={handleSearch}
      searchPlaceholder="Search locations…"
      sortField={sortField}
      sortDir={sortDir}
      onSort={handleSort}
      page={page}
      totalPages={totalPages}
      onPageChange={setPage}
    />
  );
}
