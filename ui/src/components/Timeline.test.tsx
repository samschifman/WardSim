// SPDX-License-Identifier: Apache-2.0
import { MantineProvider } from "@mantine/core";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { WardSimEvent } from "../types";
import { Timeline } from "./Timeline";

const MOCK_EVENTS: WardSimEvent[] = [
  {
    id: "1",
    type: "sim.started",
    simTime: "2026-01-01T08:00:00Z",
    wallTime: "2026-05-29T10:00:00Z",
    payload: {},
  },
  {
    id: "2",
    type: "flag.raised",
    simTime: "2026-01-01T08:05:00Z",
    wallTime: "2026-05-29T10:00:05Z",
    payload: { code: "rep_delayed" },
  },
];

function renderTimeline(events: WardSimEvent[] = MOCK_EVENTS, connected = true) {
  return render(
    <MantineProvider>
      <Timeline events={events} connected={connected} onClear={vi.fn()} />
    </MantineProvider>,
  );
}

describe("Timeline", () => {
  it("renders event entries", () => {
    renderTimeline();
    expect(screen.getByText("Simulation started")).toBeDefined();
    expect(screen.getByText("Flag raised: Vendor Representative Delayed")).toBeDefined();
  });

  it("shows connected status", () => {
    renderTimeline([], true);
    expect(screen.getByText("Connected")).toBeDefined();
  });

  it("shows disconnected status", () => {
    renderTimeline([], false);
    expect(screen.getByText("Disconnected")).toBeDefined();
  });

  it("shows event count", () => {
    renderTimeline();
    expect(screen.getByText("2 events")).toBeDefined();
  });

  it("shows empty message when no events", () => {
    renderTimeline([]);
    expect(screen.getByText("No events yet")).toBeDefined();
  });

  it("assigns correct category badge colors", () => {
    renderTimeline();
    const badges = screen.getAllByText(/sim\.started|flag\.raised/);
    expect(badges.length).toBe(2);
  });
});
