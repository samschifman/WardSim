// SPDX-License-Identifier: Apache-2.0
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  createRun,
  getClock,
  getManifests,
  getSimState,
  pause,
  reset,
  resume,
  setClock,
  start,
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

  it("getManifests calls correct URL", async () => {
    const listed = { manifests: [{ run: "ed-two-weeks", description: "Two weeks." }] };
    vi.stubGlobal("fetch", mockFetch(listed));
    const result = await getManifests();
    expect(result.manifests[0].run).toBe("ed-two-weeks");
    expect(fetch).toHaveBeenCalledWith("/api/manifests", undefined);
  });

  it("createRun sends the manifest and the seed", async () => {
    vi.stubGlobal("fetch", mockFetch({ status: "ok", runId: "run-1" }));
    await createRun("ed-two-weeks", { seed: 7 });
    expect(fetch).toHaveBeenCalledWith("/api/sim/runs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ manifest: "ed-two-weeks", seed: 7 }),
    });
  });

  it("createRun leaves the seed out when none is given", async () => {
    vi.stubGlobal("fetch", mockFetch({ status: "ok", runId: "run-1" }));
    await createRun("ed-two-weeks");
    const body = (fetch as unknown as { mock: { calls: [string, RequestInit][] } }).mock
      .calls[0][1].body;
    expect(body).toBe(JSON.stringify({ manifest: "ed-two-weeks" }));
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
