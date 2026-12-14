// SPDX-License-Identifier: Apache-2.0
/** The pure part of a list (H51): columns, sorting, search, filters and pages. */
export interface Column<T> {
  key: string;
  label: string;
  /** What the column sorts by: a number sorts as a number — durations and times included. */
  value: (row: T) => string | number | null;
  /** What it shows, if not the value as text. */
  text?: (row: T) => string;
}

export interface Filter<T> {
  label: string;
  keep: (row: T) => boolean;
}

export const PAGE = 25;

export function cellText<T>(column: Column<T>, row: T): string {
  if (column.text) return column.text(row);
  const value = column.value(row);
  return value == null ? "" : String(value);
}

/** Sorted by one column; empty values last either way; ties kept in their original order. */
export function sortRows<T>(rows: T[], column: Column<T> | undefined, descending: boolean): T[] {
  if (!column) return rows;
  const keyed = rows.map((row, i) => ({ row, i, v: column.value(row) }));
  keyed.sort((a, b) => {
    if (a.v == null && b.v == null) return a.i - b.i;
    if (a.v == null) return 1;
    if (b.v == null) return -1;
    let c: number;
    if (typeof a.v === "number" && typeof b.v === "number") c = a.v - b.v;
    else c = String(a.v).localeCompare(String(b.v), undefined, { numeric: true });
    if (descending) c = -c;
    return c !== 0 ? c : a.i - b.i;
  });
  return keyed.map((k) => k.row);
}

/** Rows whose text in any column holds every word of the search, case ignored. */
export function searchRows<T>(rows: T[], columns: Column<T>[], query: string): T[] {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return rows;
  return rows.filter((row) => {
    const text = columns.map((c) => cellText(c, row)).join(" ").toLowerCase();
    return words.every((w) => text.includes(w));
  });
}

export function pageOf<T>(rows: T[], page: number): { rows: T[]; page: number; pages: number } {
  const pages = Math.max(1, Math.ceil(rows.length / PAGE));
  const at = Math.min(Math.max(0, page), pages - 1);
  return { rows: rows.slice(at * PAGE, at * PAGE + PAGE), page: at, pages };
}
