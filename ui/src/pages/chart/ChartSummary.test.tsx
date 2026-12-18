// SPDX-License-Identifier: Apache-2.0
import { render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "../../App";

function mockFetch() {
  return vi.fn().mockImplementation((url: string) => {
    const json = (body: unknown) =>
      Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(body), text: () => Promise.resolve(JSON.stringify(body)) });
    if (url === "/fhir/Patient/p1") return json({ resourceType: "Patient", id: "p1", name: [{ family: "Doe", given: ["Ann"] }] });
    if (url.startsWith("/fhir/Observation?") && url.includes("survey")) {
      return json({
        resourceType: "Bundle",
        entry: [
          { resource: { resourceType: "Observation", id: "s1", code: { text: "NEWS2" }, valueInteger: 7, effectiveDateTime: "2027-03-01T04:00:00Z" } },
          { resource: { resourceType: "Observation", id: "v1", code: { coding: [{ display: "Vital signs panel" }] }, hasMember: [{ reference: "Observation/h1" }], effectiveDateTime: "2027-03-01T04:00:00Z" } },
        ],
      });
    }
    if (url.startsWith("/fhir/")) return json({ resourceType: "Bundle", entry: [] });
    if (url === "/api/sim/clock/reading") return json({ runId: null, runState: "IDLE", holding: false, inFlight: 0 });
    return json({});
  });
}

describe("the record page's summary", () => {
  beforeEach(() => {
    window.history.replaceState(null, "", "/ehr/patient/p1");
    vi.stubGlobal("fetch", mockFetch());
  });
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("shows an early-warning score in the summary and the vitals, and not the panel that groups them", async () => {
    render(<App />);
    // The summary card's line, and the Vitals tab's row (its panel stays mounted).
    const named = await screen.findAllByText(/NEWS2/);
    expect(named).toHaveLength(2);
    expect(within(named[0]).getByText("7")).toBeInTheDocument();
    expect(within(named[1].closest("tr") as HTMLElement).getByText("7")).toBeInTheDocument();
    expect(screen.queryByText(/Vital signs panel/)).toBeNull();
  });
});
