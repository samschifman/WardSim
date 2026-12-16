// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { acuityStep } from "./look";

describe("the look", () => {
  it("gives an acuity its step of the ramp from the vocabulary's order", () => {
    expect(acuityStep(["1", "2", "3", "4", "5"], "1")).toBe(1);
    expect(acuityStep(["1", "2", "3", "4", "5"], "5")).toBe(5);
    expect(acuityStep(["high", "low"], "low")).toBe(2);
    expect(acuityStep(["1", "2", "3", "4", "5", "6", "7", "8", "9"], "9")).toBe(5);
    expect(acuityStep(["1", "2"], "unknown")).toBe(0);
  });
});
