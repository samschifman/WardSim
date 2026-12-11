// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { DEFAULT_ADDRESS, readAddress, writeAddress } from "./address";

describe("the address", () => {
  it("round-trips everything a link carries", () => {
    const address = { t: 86400 + 3600 * 5, view: "table" as const, lens: "record" as const, selection: "place:u/p-3", record: "patient:x", expand: "u" };
    expect(readAddress(writeAddress(address))).toEqual(address);
  });

  it("falls back to the defaults for what is missing or wrong", () => {
    expect(readAddress(new URLSearchParams("t=-4&lens=nonsense"))).toEqual(DEFAULT_ADDRESS);
    expect(writeAddress(DEFAULT_ADDRESS).toString()).toBe("t=0");
  });
});
