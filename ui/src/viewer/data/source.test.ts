// SPDX-License-Identifier: Apache-2.0
import { afterEach, describe, expect, it, vi } from "vitest";

import { HttpViewSource } from "./source";

afterEach(() => vi.unstubAllGlobals());

describe("U5: the files of a run over HTTP", () => {
  it("asks again for a file that was not there yet, or that failed, and keeps one that came", async () => {
    const answers = [
      new Response("", { status: 404 }),
      new Response("", { status: 500 }),
      new Response(JSON.stringify({ step: 300, held: {} }), { status: 200 }),
    ];
    const fetched = vi.fn(async () => answers.shift() ?? new Response("{}", { status: 200 }));
    vi.stubGlobal("fetch", fetched);
    const source = new HttpViewSource("run-x");
    expect(await source.series()).toBeNull(); // not written yet
    await expect(source.series()).rejects.toThrow("500"); // asked again, and failed
    expect(await source.series()).toEqual({ step: 300, held: {} }); // asked again, and came
    expect(await source.series()).toEqual({ step: 300, held: {} });
    expect(fetched).toHaveBeenCalledTimes(3); // the one that came is kept
  });

  it("keeps no more than its bound (U9)", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response("[]", { status: 200 })));
    const source = new HttpViewSource("run-x");
    for (let h = 0; h < HttpViewSource.KEEP + 50; h++) await source.chunk(h);
    expect((source as unknown as { cache: Map<string, unknown> }).cache.size).toBe(HttpViewSource.KEEP);
  });
});
