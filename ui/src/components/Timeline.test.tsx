// SPDX-License-Identifier: Apache-2.0
import { MantineProvider } from "@mantine/core";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { CloudEvent } from "../types";
import { Timeline } from "./Timeline";

function event(
  id: string,
  type: CloudEvent["type"],
  data: Record<string, unknown>,
): CloudEvent {
  return {
    specversion: "1.0",
    id,
    source: "/wardsim/run-1",
    type,
    time: "2027-03-01T08:00:00+00:00",
    datacontenttype: "application/fhir+json",
    walltime: "2026-12-09T10:00:00+00:00",
    runid: "run-1",
    sequence: id,
    data,
  };
}

const MOCK_EVENTS: CloudEvent[] = [
  event("2", "org.wardsim.record.updated", {
    resourceType: "Encounter",
    id: "visit-7",
    status: "in-progress",
  }),
  event("1", "org.wardsim.timer.fired", { topic: "check-the-queue" }),
];

function renderTimeline(events: CloudEvent[] = MOCK_EVENTS, connected = true) {
  return render(
    <MantineProvider>
      <Timeline events={events} connected={connected} onClear={vi.fn()} />
    </MantineProvider>,
  );
}

describe("Timeline", () => {
  it("says what each event is, in FHIR terms", () => {
    renderTimeline();
    expect(screen.getByText("Encounter/visit-7 updated — in-progress")).toBeDefined();
    expect(screen.getByText("Timer fired: check-the-queue")).toBeDefined();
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

  it("labels each event by what happened", () => {
    renderTimeline();
    expect(screen.getByText("updated")).toBeDefined();
    expect(screen.getByText("timer")).toBeDefined();
  });
});
