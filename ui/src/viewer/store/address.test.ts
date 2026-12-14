// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { DEFAULT_ADDRESS, DROPPED, extendTrail, readAddress, writeAddress } from "./address";

describe("the address", () => {
  it("round-trips everything a link carries", () => {
    const address = { t: 86400 + 3600 * 5, view: "staff" as const, lens: "record" as const, selection: "place:u/p-3", record: "patient:x", expand: "u", trail: ["unit:u", "place:u/p-3"] };
    expect(readAddress(writeAddress(address))).toEqual(address);
  });

  it("keeps a trail of four and says when older steps have dropped off", () => {
    let trail: string[] = [];
    for (const step of ["a", "b", "c", "d"]) trail = extendTrail(trail, step);
    expect(trail).toEqual(["a", "b", "c", "d"]);
    trail = extendTrail(trail, "e");
    expect(trail).toEqual([DROPPED, "b", "c", "d", "e"]);
    expect(extendTrail(trail, "f")).toEqual([DROPPED, "c", "d", "e", "f"]);
  });

  it("falls back to the defaults for what is missing or wrong", () => {
    expect(readAddress(new URLSearchParams("t=-4&lens=nonsense"))).toEqual(DEFAULT_ADDRESS);
    expect(writeAddress(DEFAULT_ADDRESS).toString()).toBe("t=0");
  });
});
