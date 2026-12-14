// SPDX-License-Identifier: Apache-2.0
/**
 * One list (H51; VIEWER_DESIGN §4e): a search box, a filter, columns that sort, and pages of 25
 * under a heading that stays put. Only the page shown is built. Its search, filter, sort and page
 * survive a move of the playhead. While time plays the list holds still and says it has changed.
 * Selecting a row selects that thing and never moves the playhead.
 */
import { useContext, useEffect, useMemo, useState } from "react";

import { LookContext } from "../look";
import { ListRefresh } from "./refresh";

import { type Column, type Filter, cellText, pageOf, searchRows, sortRows } from "./table";

export interface ListProps<T> {
  title: string;
  rows: T[];
  columns: Column<T>[];
  filters?: Filter<T>[];
  rowKey: (row: T) => string;
  onSelect: (row: T) => void;
  /** What selecting a row selects, so the selected row is shown (V2). */
  selectionOf?: (row: T) => string;
  playing: boolean;
  /** The column sorted by at first, and which way. */
  initialSort?: { key: string; descending: boolean };
}

/** Each list keeps its own search, filter, sort and page: a list shown in another's place starts
 * as itself, with its own first sort (U2). */
export function ListView<T>(props: ListProps<T>) {
  return <ListBody key={props.title} {...props} />;
}

/** What a list holds, as far as a reader can see: its rows' keys and cells. */
function shape<T>(rows: T[], columns: Column<T>[], rowKey: (row: T) => string): string {
  return rows.map((r) => `${rowKey(r)}\u0000${columns.map((c) => cellText(c, r)).join("\u0000")}`).join("\u0001");
}

function ListBody<T>({ title, rows, columns, filters = [], rowKey, onSelect, selectionOf, playing, initialSort }: ListProps<T>) {
  const { selection } = useContext(LookContext);
  const [query, setQuery] = useState("");
  // The filter chosen, by what it says: the options are rebuilt from the rows as time moves, and
  // a position in them would come to mean another (U3).
  const [filterLabel, setFilterLabel] = useState(filters[0]?.label ?? "");
  const filter = Math.max(0, filters.findIndex((f) => f.label === filterLabel));
  const [sort, setSort] = useState(initialSort ?? { key: columns[0].key, descending: false });
  const [page, setPage] = useState(0);
  // While time plays, the rows shown are those of the moment it began; the newest are kept aside.
  const [wasPlaying, setWasPlaying] = useState(playing);
  const [held, setHeld] = useState<T[] | null>(playing ? rows : null);
  if (playing !== wasPlaying) {
    setWasPlaying(playing);
    setHeld(playing ? rows : null);
  }
  // A list that held nothing takes what comes; following live, it takes the latest now and then.
  const refresh = useContext(ListRefresh);
  if (playing && held !== null && held.length === 0 && rows.length > 0 && held !== rows) setHeld(rows);
  const [tick, setTick] = useState(0);
  useEffect(() => {
    if (!playing || refresh == null) return;
    const timer = setInterval(() => setTick((n) => n + 1), refresh);
    return () => clearInterval(timer);
  }, [playing, refresh]);
  const [took, setTook] = useState(0);
  if (tick !== took) {
    setTook(tick);
    setHeld(rows);
  }
  const shown = playing && held ? held : rows;
  // Changed only if what it shows would differ, not because the rows were built again (U18).
  const changed = useMemo(
    () => playing && held !== null && held !== rows && shape(held, columns, rowKey) !== shape(rows, columns, rowKey),
    [playing, held, rows, columns, rowKey],
  );

  const visible = useMemo(() => {
    const kept = filters[filter] ? shown.filter(filters[filter].keep) : shown;
    const found = searchRows(kept, columns, query);
    return sortRows(found, columns.find((c) => c.key === sort.key), sort.descending);
  }, [shown, filters, filter, columns, query, sort]);
  const at = pageOf(visible, page);

  return (
    <section className="viewer-list" aria-label={title}>
      <div className="viewer-list-tools">
        <strong>{title}</strong>
        <input aria-label={`Search ${title}`} placeholder="Search" value={query} onChange={(e) => { setQuery(e.target.value); setPage(0); }} />
        {filters.length ? (
          <select aria-label={`Filter ${title}`} value={filters[filter]?.label ?? ""} onChange={(e) => { setFilterLabel(e.target.value); setPage(0); }}>
            {filters.map((f) => <option key={f.label} value={f.label}>{f.label}</option>)}
          </select>
        ) : null}
        <span className="viewer-count">{visible.length} of {shown.length}</span>
        {changed ? <span className="viewer-note" role="status">Changed since — pause to see the latest</span> : null}
      </div>
      <div className="viewer-list-frame">
        <table className="viewer-list-table">
          <thead>
            <tr>
              {columns.map((c) => (
                <th key={c.key} aria-sort={sort.key === c.key ? (sort.descending ? "descending" : "ascending") : "none"}>
                  <button type="button" className="viewer-link" onClick={() => setSort({ key: c.key, descending: sort.key === c.key ? !sort.descending : false })}>
                    {c.label}{sort.key === c.key ? (sort.descending ? " ▼" : " ▲") : ""}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {at.rows.map((row) => (
              <tr
                key={rowKey(row)}
                tabIndex={0}
                className={selectionOf && selection === selectionOf(row) ? "selected" : undefined}
                aria-selected={selectionOf ? selection === selectionOf(row) : undefined}
                onClick={() => onSelect(row)}
                onKeyDown={(e) => { if (e.key === "Enter") onSelect(row); }}
              >
                {columns.map((c) => <td key={c.key}>{cellText(c, row)}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
        {visible.length === 0 ? (
          <p className="viewer-empty">{shown.length ? "Nothing matches the search and filter." : "Nothing to list at this moment."}</p>
        ) : null}
      </div>
      <div className="viewer-pages">
        <button type="button" disabled={at.page === 0} onClick={() => setPage(at.page - 1)}>Previous</button>
        <span>Page {at.page + 1} of {at.pages}</span>
        <button type="button" disabled={at.page >= at.pages - 1} onClick={() => setPage(at.page + 1)}>Next</button>
      </div>
    </section>
  );
}
