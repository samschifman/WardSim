// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { ruleFor, scoreOf, shadeOf } from "./scores";
import type { Layout } from "./types";

/** Invented names and numbers: the rule comes from the layout, never from the viewer. */
const layout: Layout = {
  board: [], strips: [], chart: [], devices: [],
  scores: [{ score: "tally-a", label: "Tally A", codes: [{ system: "http://example.org/codes", code: "T-1" }] }],
  calls: [
    { unit: "north-1", score: "tally-a", review: 4, call: 9 },
    { unit: "north-2", score: "tally-a", review: 4, call: 9 },
  ],
};

describe("a score's shade, by the hospital's own rule", () => {
  it("knows a score by the codes the layout gives it", () => {
    expect(scoreOf(layout, [{ system: "http://example.org/codes", code: "T-1" }])?.score).toBe("tally-a");
    expect(scoreOf(layout, [{ system: "http://example.org/codes", code: "T-2" }])).toBeNull();
  });
  it("shades from the review total, and more strongly from the call total", () => {
    const rule = ruleFor(layout, "tally-a");
    expect(shadeOf(3, rule)).toBeNull();
    expect(shadeOf(4, rule)).toBe("score-review");
    expect(shadeOf(9, rule)).toBe("score-call");
  });
  it("shades nothing when units' rules differ and none is named, or there is no rule", () => {
    const split: Layout = { ...layout, calls: [...layout.calls!, { unit: "south-1", score: "tally-a", review: 2, call: 5 }] };
    expect(ruleFor(split, "tally-a")).toBeNull();
    expect(ruleFor(split, "tally-a", "south-1")?.call).toBe(5);
    expect(shadeOf(9, ruleFor({ ...layout, calls: [] }, "tally-a"))).toBeNull();
  });
});
