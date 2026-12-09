// SPDX-License-Identifier: Apache-2.0
import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "./App";

function mockFetchResponses() {
  return vi.fn().mockImplementation((url: string) => {
    const json = (body: unknown) =>
      Promise.resolve({
        ok: true,
        status: 200,
        json: () => Promise.resolve(body),
        text: () => Promise.resolve(JSON.stringify(body)),
      });

    if (url === "/api/sim/state") return json({ state: "IDLE", runId: null });
    if (url === "/api/sim/clock")
      return json({ simTime: "2026-01-01T08:00:00Z", factor: 1, running: false });
    if (url === "/api/manifests")
      return json({
        manifests: [{ run: "ed-two-weeks", description: "Two simulated weeks." }],
      });
    if (url.startsWith("/fhir/"))
      return json({ entry: [] });
    if (url.startsWith("/api/sim/"))
      return json({ status: "ok" });

    return json({});
  });
}

describe("App acceptance", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", mockFetchResponses());
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders the dashboard with controls in IDLE state", async () => {
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("IDLE")).toBeInTheDocument();
    });

    expect(screen.getByRole("button", { name: "Start" })).toBeDisabled();
    expect(screen.getByText("No events yet")).toBeInTheDocument();
  });

  it("shows the run picker", async () => {
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("Run manifest")).toBeInTheDocument();
    });

    expect(screen.getByRole("button", { name: "Create run" })).toBeDisabled();
  });

  it("has no command, scorecard or scheduling view", async () => {
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("Event Log")).toBeInTheDocument();
    });
    expect(screen.queryByRole("link", { name: "Scheduling" })).toBeNull();
    expect(screen.queryByText(/scorecard/i)).toBeNull();
    const calls = (fetch as unknown as { mock: { calls: [string][] } }).mock.calls;
    for (const [url] of calls) {
      expect(url).not.toMatch(/commands|scorecards|scenarios|metrics/);
    }
  });

  it("renders the event log section", async () => {
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("Event Log")).toBeInTheDocument();
    });
  });
});
