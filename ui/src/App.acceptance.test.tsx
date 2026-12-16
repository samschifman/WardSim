// SPDX-License-Identifier: Apache-2.0
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "./App";

function mockFetchResponses() {
  return vi.fn().mockImplementation((url: string, init?: RequestInit) => {
    const json = (body: unknown) =>
      Promise.resolve({
        ok: true,
        status: 200,
        json: () => Promise.resolve(body),
        text: () => Promise.resolve(JSON.stringify(body)),
      });
    if (url === "/api/sim/clock/reading")
      return json({ runId: null, runState: "IDLE", holding: false, inFlight: 0 });
    if (url === "/api/manifests")
      return json({ manifests: [{ run: "hospital-two-weeks-plain", description: "Two simulated weeks." }] });
    if (url === "/api/observer/playback")
      return json({ status: "ok", runs: [{ runId: "run-1", run: "hospital-two-weeks-plain", seed: 7, finished: true }] });
    if (url === "/api/sim/runs" && init?.method === "POST") return json({ status: "ok", runId: "run-2" });
    if (url.startsWith("/api/sim/")) return json({ status: "ok" });
    return json({});
  });
}

describe("App acceptance: the viewer replaces the dashboard", () => {
  beforeEach(() => {
    window.history.replaceState(null, "", "/");
    vi.stubGlobal("fetch", mockFetchResponses());
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("lists the runs there are to watch", async () => {
    render(<App />);
    const runs = await screen.findByRole("table", { name: "Runs" });
    expect(within(runs).getByText("run-1")).toBeInTheDocument();
    expect(within(runs).getByRole("link", { name: "Open" })).toHaveAttribute("href", "/viewer/run-1");
  });

  it("gives the operator a manifest to choose and a run to start, from the viewer", async () => {
    render(<App />);
    const operator = await screen.findByRole("group", { name: "Operator" });
    // Wait for the engine's answer to show, then check once: while the page is loading the
    // message may show for a moment, and that is not a failure (CHANGES_NEEDED 27.1).
    await waitFor(() => expect(within(operator).getByLabelText("Run state")).toHaveTextContent("IDLE"));
    expect(within(operator).queryByText("engine not reachable")).toBeNull();
    const create = within(operator).getByRole("button", { name: "Create and start" });
    expect(create).toBeDisabled();
    await waitFor(() => expect(within(operator).getByRole("option", { name: "hospital-two-weeks-plain" })).toBeInTheDocument());
    fireEvent.change(within(operator).getByLabelText("Run manifest"), { target: { value: "hospital-two-weeks-plain" } });
    fireEvent.click(create);
    const calls = (fetch as unknown as { mock: { calls: [string, RequestInit?][] } }).mock.calls;
    await waitFor(() => expect(calls.some(([url]) => url === "/api/sim/start")).toBe(true));
    expect(within(operator).getByRole("button", { name: "Pause" })).toBeDisabled();
  });

  it("has no command, scorecard or scheduling view", async () => {
    render(<App />);
    await screen.findByText("Runs to watch");
    expect(screen.queryByText(/scorecard/i)).toBeNull();
    const calls = (fetch as unknown as { mock: { calls: [string][] } }).mock.calls;
    for (const [url] of calls) {
      expect(url).not.toMatch(/commands|scorecards|scenarios|metrics/);
    }
  });
});
