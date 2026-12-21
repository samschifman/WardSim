// SPDX-License-Identifier: Apache-2.0
/** A patient's chart on the Record page (0.10.1), from invented resources: observations as a ward
 * chart with the score at the foot, shaded by the layout's rule; and the new sections' entries. */
import { render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import type { Layout } from "../viewer/model/types";
import { chartModel, type O } from "./chartModel";
import { entryOf } from "./entries";

/** Invented codes and numbers: the rule and the score's codes come from the layout. */
const layout: Layout = {
  board: [], strips: [], chart: [], devices: [],
  scores: [{ score: "tally-a", label: "Tally A", codes: [{ system: "http://example.org/c", code: "T-1" }] }],
  calls: [{ unit: "north-1", score: "tally-a", review: 4, call: 9 }],
};

function reading(id: string, at: string, text: string, value: Partial<O>): O {
  return { resourceType: "Observation", id, effectiveDateTime: at, code: { text }, category: [{ coding: [{ code: "vital-signs" }] }], ...value } as O;
}
function tally(id: string, at: string, n: number): O {
  return { resourceType: "Observation", id, effectiveDateTime: at, code: { text: "Tally A", coding: [{ system: "http://example.org/c", code: "T-1" }] }, valueInteger: n } as unknown as O;
}

describe("observations as a ward chart", () => {
  const all = [
    reading("a1", "2027-03-01T02:00:00Z", "Breaths", { valueQuantity: { value: 18 } }),
    reading("a2", "2027-03-01T02:00:00Z", "Pressure", { component: [{ valueQuantity: { value: 120 } }, { valueQuantity: { value: 70 } }] } as Partial<O>),
    tally("a3", "2027-03-01T02:00:00Z", 2),
    reading("b1", "2027-03-01T06:00:00Z", "Breaths", { valueQuantity: { value: 26 } }),
    tally("b3", "2027-03-01T06:00:00Z", 9),
    { resourceType: "Observation", id: "panel", effectiveDateTime: "2027-03-01T06:00:00Z", code: { text: "Grouping" }, hasMember: [{ reference: "Observation/b1" }] } as unknown as O,
  ];

  it("puts a set in a column, oldest first, readings down and the score at the foot", () => {
    const model = chartModel(all, layout);
    expect(model.times).toEqual(["2027-03-01T02:00:00Z", "2027-03-01T06:00:00Z"]);
    expect(model.rows.map((r) => r.label)).toEqual(["Breaths", "Pressure", "Tally A"]);
    expect(model.rows[2]).toMatchObject({ score: true, rule: { review: 4, call: 9 } });
    expect(model.cells.get("2027-03-01T06:00:00Z")?.get("score:tally-a")?.valueInteger).toBe(9);
  });

  it("names a reading by the layout's words for its code, before the record's own", () => {
    const named: Layout = { ...layout, codes: [{ system: "http://example.org/c", code: "B-1", label: "Breaths short" }] };
    const r = reading("n1", "2027-03-01T02:00:00Z", "Breaths, long name", { valueQuantity: { value: 18 } });
    (r.code as { coding?: unknown[] }).coding = [{ system: "http://example.org/c", code: "B-1" }];
    expect(chartModel([r], named).rows[0].label).toBe("Breaths short");
  });

  it("has no row for a panel that only groups others", () => {
    expect(chartModel(all, layout).rows.some((r) => r.label === "Grouping")).toBe(false);
  });

  it("knows no score without a layout that names it, and shades none", () => {
    const model = chartModel(all, null);
    expect(model.rows.find((r) => r.label === "Tally A")?.rule).toBeNull();
  });
});

describe("the chart's sections", () => {
  function shown(node: React.ReactNode) {
    render(<MemoryRouter>{node}</MemoryRouter>);
  }

  it("says what a task is, when it was asked for, and its status", () => {
    const e = entryOf({ resourceType: "Task", id: "t1", authoredOn: "2027-03-01T07:44:00Z", status: "in-progress", code: { text: "Ask the north team" } });
    expect(e.when).toBe("2027-03-01T07:44:00Z");
    expect(e.what).toBe("Ask the north team");
    expect(e.status).toBe("in-progress");
  });

  it("says where a visit is and since when", () => {
    const e = entryOf({ resourceType: "Encounter", id: "v1", status: "in-progress", type: [{ text: "Stay" }], period: { start: "2027-02-27T08:40:00Z" }, location: [{ location: { reference: "Location/north-1", display: "North One" } }] });
    expect(e.what).toBe("Stay");
    shown(<>{e.detail}</>);
    expect(screen.getByRole("link", { name: "North One" })).toHaveAttribute("href", "/ehr/location/north-1");
  });

  it("says a visit with neither a type nor a class is a visit, rather than failing", () => {
    expect(entryOf({ resourceType: "Encounter", id: "v2", status: "finished" }).what).toBe("Visit");
  });

  it("quotes a note and a message", () => {
    expect(entryOf({ resourceType: "DocumentReference", id: "d1", date: "2027-03-01T07:05:00Z", type: { coding: [{ display: "A note" }] }, description: "Looks unwell" }).detail).toBe("“Looks unwell”");
    const m = entryOf({ resourceType: "Communication", id: "c1", sent: "2027-03-01T07:06:00Z", payload: [{ contentString: "Please come" }] });
    expect(m.detail).toBe("“Please come”");
  });

  it("shows a code the record gives no words for as a code, so it is seen", () => {
    shown(<>{entryOf({ resourceType: "Condition", id: "p1", code: { coding: [{ system: "http://example.org/c", code: "X-9" }] } }).what}</>);
    expect(within(document.body).getByText(/X-9/)).toBeInTheDocument();
  });
});
