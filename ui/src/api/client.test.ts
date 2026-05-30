// SPDX-License-Identifier: Apache-2.0
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  getClock,
  getEvents,
  getMetrics,
  getScenarios,
  getSimState,
  pause,
  reset,
  resume,
  selectScenario,
  setClock,
  start,
  step,
  stop,
} from "./client";

function mockFetch(body: unknown, status = 200) {
  return vi.fn().mockResolvedValue({
    ok: status >= 200 && status < 300,
    status,
    statusText: "OK",
    json: () => Promise.resolve(body),
    text: () => Promise.resolve(JSON.stringify(body)),
  });
}

describe("API client", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", mockFetch({}));
  });
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("getSimState calls correct URL", async () => {
    const data = { state: "IDLE", runId: null };
    vi.stubGlobal("fetch", mockFetch(data));
    const result = await getSimState();
    expect(result).toEqual(data);
    expect(fetch).toHaveBeenCalledWith("/api/sim/state", undefined);
  });

  it("getClock calls correct URL", async () => {
    const data = { simTime: "2026-01-01T08:00:00Z", factor: 1, running: false };
    vi.stubGlobal("fetch", mockFetch(data));
    const result = await getClock();
    expect(result).toEqual(data);
  });

  it("getMetrics calls correct URL", async () => {
    vi.stubGlobal("fetch", mockFetch({ cancellations: 0 }));
    await getMetrics();
    expect(fetch).toHaveBeenCalledWith("/api/sim/metrics", undefined);
  });

  it("getScenarios calls correct URL", async () => {
    vi.stubGlobal("fetch", mockFetch({ scenarios: ["knee_replacement"] }));
    const result = await getScenarios();
    expect(result.scenarios).toEqual(["knee_replacement"]);
  });

  it("getEvents passes since param", async () => {
    vi.stubGlobal("fetch", mockFetch({ events: [] }));
    await getEvents(5);
    expect(fetch).toHaveBeenCalledWith("/api/events?since=5", undefined);
  });

  it("selectScenario sends POST with body", async () => {
    vi.stubGlobal("fetch", mockFetch({ status: "ok" }));
    await selectScenario("knee_replacement", { factor: 100 });
    expect(fetch).toHaveBeenCalledWith("/api/sim/scenario", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scenario: "knee_replacement", factor: 100 }),
    });
  });

  it("start sends POST", async () => {
    vi.stubGlobal("fetch", mockFetch({ status: "ok", runId: "abc" }));
    const result = await start();
    expect(result.runId).toBe("abc");
  });

  it("stop sends POST", async () => {
    vi.stubGlobal("fetch", mockFetch({ status: "ok" }));
    await stop();
    expect(fetch).toHaveBeenCalledWith("/api/sim/stop", expect.objectContaining({ method: "POST" }));
  });

  it("pause sends POST", async () => {
    vi.stubGlobal("fetch", mockFetch({ status: "ok" }));
    await pause();
    expect(fetch).toHaveBeenCalledWith("/api/sim/pause", expect.objectContaining({ method: "POST" }));
  });

  it("resume sends POST", async () => {
    vi.stubGlobal("fetch", mockFetch({ status: "ok" }));
    await resume();
    expect(fetch).toHaveBeenCalledWith("/api/sim/resume", expect.objectContaining({ method: "POST" }));
  });

  it("step sends POST", async () => {
    vi.stubGlobal("fetch", mockFetch({ status: "ok", advanced: true }));
    const result = await step();
    expect(result.advanced).toBe(true);
  });

  it("reset sends POST", async () => {
    vi.stubGlobal("fetch", mockFetch({ status: "ok" }));
    await reset();
    expect(fetch).toHaveBeenCalledWith("/api/sim/reset", expect.objectContaining({ method: "POST" }));
  });

  it("setClock sends factor in body", async () => {
    vi.stubGlobal("fetch", mockFetch({ status: "ok" }));
    await setClock(500);
    expect(fetch).toHaveBeenCalledWith("/api/sim/clock", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ factor: 500 }),
    });
  });

  it("throws on non-ok response", async () => {
    vi.stubGlobal("fetch", mockFetch("conflict", 409));
    await expect(getSimState()).rejects.toThrow("409");
  });
});
