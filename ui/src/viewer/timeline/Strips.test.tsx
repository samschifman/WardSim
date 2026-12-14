// SPDX-License-Identifier: Apache-2.0
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { Series } from "../data/source";
import type { LogEntry } from "../model/types";
import { Strips } from "./Strips";

const SERIES: Series = {
  step: 300,
  held: {},
  strips: [
    { label: "Arrivals", unit: "u", form: "count", values: [0, 2, 0, 1, 1, 0] },
    { label: "In use", unit: "u", form: "occupancy", values: [1, 1, 1, 2, 2, 2] },
  ],
  agents: [0, 0, 0, 0, 3, 0],
  shifts: [0, 1, 0, 0, 0, 0],
  behind: [0, 0, 1, 0, 0, 0],
};
const DISRUPTIONS: LogEntry[] = [
  { seq: 9, simTime: 610, kind: "disruption", payload: { name: "Two nurses off sick", change: "staff_absent" } },
  { seq: 30, simTime: 1500, kind: "disruption", payload: { name: "Ward closed", change: "close_unit" } },
];

function draw(collapsed = false) {
  const onSelect = vi.fn();
  const onSeek = vi.fn();
  render(
    <Strips series={SERIES} disruptions={DISRUPTIONS} start="2027-03-01T00:00:00Z" end={1800} t={900} window={[0, 1800]} collapsed={collapsed} bookmarks={[300]} onSeek={onSeek} onSelect={onSelect} />,
  );
  return { onSelect, onSeek };
}

describe("the strips", () => {
  it("shows every disruption, selectable", () => {
    const { onSelect } = draw();
    expect(screen.getByText("disruptions · 2")).toBeInTheDocument();
    fireEvent.click(screen.getByLabelText(/Ward closed/));
    expect(onSelect).toHaveBeenCalledWith("disruption:30");
  });

  it("draws the layout's strips, agents, shift changes and record behind; one strip when collapsed", () => {
    draw();
    for (const label of ["Arrivals", "In use", "agents' writes", "shift changes", "record behind"]) {
      expect(screen.getAllByText(label).length).toBeGreaterThan(0);
    }
    expect(screen.getByRole("img", { name: /Arrivals: 1 now/ })).toBeInTheDocument();
  });

  it("collapses to one strip and keeps the disruptions", () => {
    draw(true);
    expect(screen.queryByText("In use")).toBeNull();
    expect(screen.queryByText("agents' writes")).toBeNull();
    expect(screen.getByText("disruptions · 2")).toBeInTheDocument();
  });
});
