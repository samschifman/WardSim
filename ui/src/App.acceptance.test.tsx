// SPDX-License-Identifier: Apache-2.0
/** The one frame (0.10.1): every page has the bar, and from every page the run list and the Record
 * are one click away; a dead address and a chart each lead back. */
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { App, AppRoutes } from "./App";
import { SimProvider } from "./context/SimContext";

/** Invented names only. */
const PATIENT = { resourceType: "Patient", id: "pt-1", name: [{ given: ["Ada"], family: "Invented" }], birthDate: "1950-01-02", gender: "female", identifier: [{ value: "000001" }] };

function mockFetchResponses() {
  return vi.fn().mockImplementation((url: string, init?: RequestInit) => {
    const json = (body: unknown, status = 200) =>
      Promise.resolve({
        ok: status < 400,
        status,
        json: () => Promise.resolve(body),
        text: () => Promise.resolve(JSON.stringify(body)),
      });
    if (url === "/api/sim/clock/reading")
      return json({ runId: null, runState: "IDLE", holding: false, inFlight: 0 });
    if (url === "/api/sim/state") return json({ state: "COMPLETED", runId: "run-1" });
    if (url === "/api/sim/clock") return json({ simTime: "2027-03-03T00:00:00Z", factor: 600 });
    if (url === "/api/manifests")
      return json({ manifests: [{ run: "hospital-two-weeks-plain", description: "Two simulated weeks." }] });
    if (url === "/api/observer/playback")
      return json({ status: "ok", runs: [{ runId: "run-1", run: "hospital-two-weeks-plain", seed: 7, finished: true, made: "2026-12-18T19:05:00Z", lengthSeconds: 604800, ended: "completed" }] });
    if (url === "/api/sim/runs" && init?.method === "POST") return json({ status: "ok", runId: "run-2" });
    if (url.startsWith("/api/sim/")) return json({ status: "ok" });
    if (url.startsWith("/api/observer/runs/")) return json({ detail: "no such run" }, 404);
    if (url === "/fhir/Patient/pt-1") return json(PATIENT);
    if (url.startsWith("/fhir/")) return json({ resourceType: "Bundle", total: 0, entry: [] });
    return json({});
  });
}

function at(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <SimProvider>
        <AppRoutes />
      </SimProvider>
    </MemoryRouter>,
  );
}

function bar() {
  return screen.getByRole("navigation", { name: "WardSim" });
}

describe("the one frame", () => {
  beforeEach(() => {
    window.history.replaceState(null, "", "/");
    vi.stubGlobal("fetch", mockFetchResponses());
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("opens on the run list, which says when each run was made, how long it is and how it ended", async () => {
    render(<App />);
    const runs = await screen.findByRole("table", { name: "Runs" });
    expect(within(runs).getByText("run-1")).toBeInTheDocument();
    expect(within(runs).getByText("7 d")).toBeInTheDocument();
    expect(within(runs).getByText("completed")).toBeInTheDocument();
    expect(within(runs).getByRole("link", { name: "Open" })).toHaveAttribute("href", "/viewer/run-1");
    expect(within(bar()).getByRole("link", { name: "Runs" })).toHaveAttribute("aria-current", "page");
    expect(within(bar()).getByRole("link", { name: "Record" })).toHaveAttribute("href", "/ehr");
    await waitFor(() => expect(document.title).toBe("Runs · WardSim"));
  });

  it("starts a run from the run list, and shows the run's own controls only when there is one", async () => {
    render(<App />);
    const start = await screen.findByRole("group", { name: "Start a run" });
    await waitFor(() => expect(within(start).getByLabelText("Run state")).toHaveTextContent("No run is going"));
    expect(screen.queryByRole("group", { name: "The run now going" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Pause" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Reset" })).toBeNull();
    const create = within(start).getByRole("button", { name: "Create and start" });
    expect(create).toBeDisabled();
    await waitFor(() => expect(within(start).getByRole("option", { name: "hospital-two-weeks-plain" })).toBeInTheDocument());
    fireEvent.change(within(start).getByLabelText("Run manifest"), { target: { value: "hospital-two-weeks-plain" } });
    fireEvent.click(create);
    const calls = (fetch as unknown as { mock: { calls: [string, RequestInit?][] } }).mock.calls;
    await waitFor(() => expect(calls.some(([url]) => url === "/api/sim/start")).toBe(true));
  });

  it("leads from a dead address to the run list", async () => {
    at("/no/such/page");
    expect(await screen.findByRole("link", { name: "See the runs" })).toHaveAttribute("href", "/viewer");
    expect(screen.getByRole("link", { name: "WardSim" })).toHaveAttribute("href", "/viewer");
  });

  it("leads from a run that is not there to the run list", async () => {
    at("/viewer/run-gone");
    expect(await screen.findByRole("link", { name: "See the runs" })).toHaveAttribute("href", "/viewer");
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
    expect(within(bar()).getByRole("link", { name: "Runs" })).toHaveAttribute("href", "/viewer");
  });

  it("says whose record the Record page holds, and leads to that run", async () => {
    at("/ehr");
    expect(await screen.findByRole("link", { name: "run-1" })).toHaveAttribute("href", "/viewer/run-1");
    expect(within(bar()).getByRole("link", { name: "Record" })).toHaveAttribute("aria-current", "page");
    expect(screen.getByRole("heading", { name: "The record, as agents read it" })).toBeInTheDocument();
  });

  it("leads from a patient's chart back to the patients", async () => {
    at("/ehr/patient/pt-1");
    expect(await screen.findByRole("link", { name: "Patients" })).toHaveAttribute("href", "/ehr");
    await waitFor(() => expect(document.title).toBe("Ada Invented · Record · WardSim"));
    // Every section the chart has, as a pill; an empty one says so in the record's words.
    const pills = screen.getByRole("tablist", { name: "Sections" });
    for (const name of ["Summary", "Observations", "Problems", "Visits", "Tasks", "Notes"]) {
      expect(within(pills).getByRole("tab", { name: new RegExp(`^${name}`) })).toBeInTheDocument();
    }
    expect((await screen.findAllByText("None in the record")).length).toBeGreaterThan(0);
  });
});
