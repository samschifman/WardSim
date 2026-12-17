// SPDX-License-Identifier: Apache-2.0
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

// What the client does beyond naming a URL: a GET gives back the JSON, a POST sends JSON with
// its header, an optional field is left out, and an error answer throws. A test per route would
// only repeat the route's one line.
import { createRun, getSimState } from "./client";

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

  it("a GET gives back the JSON answered", async () => {
    const data = { state: "IDLE", runId: null };
    vi.stubGlobal("fetch", mockFetch(data));
    const result = await getSimState();
    expect(result).toEqual(data);
    expect(fetch).toHaveBeenCalledWith("/api/sim/state", undefined);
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

  it("throws on non-ok response", async () => {
    vi.stubGlobal("fetch", mockFetch("conflict", 409));
    await expect(getSimState()).rejects.toThrow("409");
  });
});
