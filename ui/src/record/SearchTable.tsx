// SPDX-License-Identifier: Apache-2.0
/** A search of the record as a table in the viewer's look (0.10.1, 31.8): sorted by a column the
 * server can sort by, paged, with the number found. */
import { useMemo, useState, type ReactNode } from "react";

import type { FhirResource } from "../fhir/useFhirSearch";
import { useFhirSearchParams } from "../fhir/useFhirSearchParams";

export interface Column<T> {
  header: string;
  /** The search parameters the server sorts this column by, if it can: "family,given". */
  sort?: string;
  cell: (row: T) => ReactNode;
}

export function SearchTable<T extends FhirResource>({
  type,
  params,
  columns,
  sort,
  label,
  refreshKey,
  pageSize = 20,
  empty = "None in the record",
}: {
  type: string;
  /** The search, without sort or paging. */
  params: Record<string, string>;
  columns: Column<T>[];
  /** The sort to begin with: a column's `sort`, `-` before it for newest or largest first. */
  sort: string;
  label: string;
  refreshKey?: number;
  pageSize?: number;
  empty?: string;
}) {
  const [order, setOrder] = useState(sort);
  const key = JSON.stringify(params);
  // The page goes back to the first whenever the search changes.
  const [paged, setPaged] = useState<{ key: string; page: number }>({ key, page: 1 });
  const page = paged.key === key ? paged.page : 1;
  const setPage = (to: number) => setPaged({ key, page: to });
  const search = useMemo(() => {
    // "-family,given" is newest or largest first by each of them.
    const down = order.startsWith("-");
    const sortBy = order.replace(/^-/, "").split(",").map((s) => `${down ? "-" : ""}${s}`).join(",");
    const p: Record<string, string> = { ...JSON.parse(key), _count: String(pageSize), _total: "accurate", _sort: sortBy };
    if (page > 1) p._offset = String((page - 1) * pageSize);
    return p;
  }, [key, order, page, pageSize]);
  const { data, total, loading, error } = useFhirSearchParams<T>(type, search, refreshKey);
  const pages = Math.max(1, Math.ceil(total / pageSize));
  const by = order.replace(/^-/, "");
  const down = order.startsWith("-");
  return (
    <div className="viewer-table-block">
      <div className="viewer-table-frame">
        {error ? (
          <p className="viewer-empty" role="alert">The record server did not answer: {error.message}</p>
        ) : loading && data.length === 0 ? (
          <p className="viewer-empty">…</p>
        ) : data.length === 0 ? (
          <p className="viewer-empty viewer-none">{empty}</p>
        ) : (
          <table className="viewer-list-table" aria-label={label}>
            <thead>
              <tr>
                {columns.map((c) => (
                  <th key={c.header} aria-sort={c.sort && c.sort === by ? (down ? "descending" : "ascending") : undefined}>
                    {c.sort ? (
                      <button
                        type="button"
                        className="viewer-link"
                        onClick={() => {
                          setOrder(c.sort === by ? (down ? c.sort! : `-${c.sort}`) : c.sort!);
                          setPage(1);
                        }}
                      >
                        {c.header}
                        {c.sort === by ? (down ? " ▼" : " ▲") : ""}
                      </button>
                    ) : (
                      c.header
                    )}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.map((row, i) => (
                <tr key={row.id ?? i}>
                  {columns.map((c) => <td key={c.header}>{c.cell(row)}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      <div className="viewer-pages">
        <span>{total.toLocaleString("en-GB")} in the record</span>
        {pages > 1 ? (
          <>
            <span>Page {page} of {pages}</span>
            <button type="button" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
            <button type="button" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button>
          </>
        ) : null}
      </div>
    </div>
  );
}
