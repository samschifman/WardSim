// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import { recordAgrees } from "./recordModel";

const cell = { status: "free" as const, staffed: true, state: "", reserved: false };

describe("whether the record's word on a place is so", () => {
  it("takes the three plain words as they are", () => {
    expect(recordAgrees("U", cell)).toBe(true);
    expect(recordAgrees("O", cell)).toBe(false);
    expect(recordAgrees("O", { ...cell, status: "held" })).toBe(true);
    expect(recordAgrees("C", { ...cell, staffed: false })).toBe(true);
  });
  it("takes unoccupied for a place kept for someone, and housekeeping for one not ready", () => {
    expect(recordAgrees("U", { ...cell, status: "held", reserved: true })).toBe(true);
    expect(recordAgrees("H", { ...cell, state: "dirty" })).toBe(true);
    expect(recordAgrees("H", cell)).toBe(false);
    expect(recordAgrees("H", { ...cell, state: "clean" })).toBe(false);
  });
});
