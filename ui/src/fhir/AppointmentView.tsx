// SPDX-License-Identifier: Apache-2.0
import { useCallback, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import type { Column } from "./FhirTable";
import { FhirTable } from "./FhirTable";
import type { FhirResource } from "./useFhirSearch";
import { useFhirSearchParams } from "./useFhirSearchParams";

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

const PAGE_SIZE = 20;

const COLUMNS: Column<Appointment>[] = [
  { header: "Status", sortKey: "status", accessor: (a) => a.status ?? "—" },
  { header: "Start", sortKey: "date", accessor: (a) => a.start ?? "—" },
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
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [sortField, setSortField] = useState("date");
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
    if (debouncedSearch) p["patient.name:contains"] = debouncedSearch;
    return p;
  }, [debouncedSearch, sortField, sortDir, page]);

  const { data, loading, error, total } = useFhirSearchParams<Appointment>("Appointment", params, refreshKey);
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <FhirTable
      data={data}
      columns={COLUMNS}
      loading={loading}
      error={error}
      onRowClick={(a) => a.id && navigate(`/ehr/appointment/${a.id}`)}
      searchValue={search}
      onSearchChange={handleSearch}
      searchPlaceholder="Search by patient name…"
      sortField={sortField}
      sortDir={sortDir}
      onSort={handleSort}
      page={page}
      totalPages={totalPages}
      onPageChange={setPage}
    />
  );
}
