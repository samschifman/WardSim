// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { type Column, PAGE, pageOf, searchRows, sortRows } from "./table";

interface Row {
  id: string;
  waited: number | null;
  at: number;
  where: string;
}

const ROWS: Row[] = [
  { id: "p/10", waited: 7200, at: 3600 * 30, where: "Bay 10" },
  { id: "p/9", waited: 90, at: 3600 * 2, where: "Bay 9" },
  { id: "p/100", waited: null, at: 3600 * 100, where: "Bed 2" },
  { id: "p/2", waited: 600, at: 3600 * 2, where: "Bay 2" },
];
const id: Column<Row> = { key: "id", label: "Id", value: (r) => r.id };
const waited: Column<Row> = { key: "waited", label: "Waited", value: (r) => r.waited, text: (r) => (r.waited == null ? "" : `${Math.round(r.waited / 60)}m`) };
const at: Column<Row> = { key: "at", label: "When", value: (r) => r.at };
const where: Column<Row> = { key: "where", label: "Where", value: (r) => r.where };

describe("a list's columns", () => {
  it("sort durations as durations, not as text", () => {
    expect(sortRows(ROWS, waited, false).map((r) => r.id)).toEqual(["p/9", "p/2", "p/10", "p/100"]);
    expect(sortRows(ROWS, waited, true).map((r) => r.id)).toEqual(["p/10", "p/2", "p/9", "p/100"]);
  });

  it("sort times as times, ties kept in order", () => {
    expect(sortRows(ROWS, at, false).map((r) => r.id)).toEqual(["p/9", "p/2", "p/10", "p/100"]);
  });

  it("sort text with its numbers in number order", () => {
    expect(sortRows(ROWS, id, false).map((r) => r.id)).toEqual(["p/2", "p/9", "p/10", "p/100"]);
    expect(sortRows(ROWS, where, false).map((r) => r.where)).toEqual(["Bay 2", "Bay 9", "Bay 10", "Bed 2"]);
  });

  it("search the text shown, every word", () => {
    expect(searchRows(ROWS, [id, waited, where], "bay 2m").map((r) => r.id)).toEqual(["p/9"]);
    expect(searchRows(ROWS, [id, waited, where], "120m").map((r) => r.id)).toEqual(["p/10"]);
  });

  it("page in twenty-fives", () => {
    const many = Array.from({ length: 60 }, (_, i) => i);
    expect(pageOf(many, 0).rows).toHaveLength(PAGE);
    expect(pageOf(many, 2)).toEqual({ rows: many.slice(50), page: 2, pages: 3 });
    expect(pageOf(many, 9).page).toBe(2);
  });
});
