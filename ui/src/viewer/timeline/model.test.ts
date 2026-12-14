// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import type { Series } from "../data/source";
import type { LogEntry } from "../model/types";
import { jumpKinds, nextMoment, nightSpans, quietSteps, skipQuiet, windowAround } from "./model";

const SERIES: Series = {
  step: 300,
  held: {},
  strips: [
    { label: "Arrivals", unit: "u", form: "count", values: [0, 2, 0, 0, 1] },
    { label: "In use", unit: "u", form: "occupancy", values: [1, 1, 1, 2, 2] },
  ],
  agents: [0, 0, 0, 0, 3],
  activity: [5, 9, 1, 4, 8],
};
const DISRUPTION: LogEntry = { seq: 9, simTime: 610, kind: "disruption", payload: { name: "x" } };

describe("the timeline's model", () => {
  it("offers to jump to what the layout and the log have", () => {
    const kinds = jumpKinds(SERIES, [DISRUPTION]);
    expect(kinds.map((k) => k.label)).toEqual(["Arrivals", "Disruption", "Agent action"]);
    expect(kinds[0].moments).toEqual([300, 1200]);
    expect(nextMoment(kinds[0].moments, 300, true)).toBe(1200);
    expect(nextMoment(kinds[0].moments, 1200, false)).toBe(300);
    expect(nextMoment(kinds[0].moments, 1200, true)).toBeNull();
  });

  it("finds quiet stretches and skips them", () => {
    const quiet = quietSteps(SERIES, [DISRUPTION]);
    expect(quiet).toEqual([true, false, false, false, false]);
    expect(quietSteps({ ...SERIES, agents: [0, 0, 0, 0, 0] }, [])).toEqual([true, false, true, false, false]);
    expect(skipQuiet([true, true, false], 300, 10)).toBe(600);
  });

  it("shades night from 20:00 to 06:00 by the run's clock", () => {
    expect(nightSpans("2027-03-01T00:00:00Z", 2 * 86400)).toEqual([
      [0, 6 * 3600],
      [20 * 3600, 30 * 3600],
      [44 * 3600, 48 * 3600],
    ]);
  });

  it("keeps the zoom window inside the run", () => {
    expect(windowAround(100, 10 * 86400, 86400)).toEqual([0, 86400]);
    expect(windowAround(5 * 86400, 10 * 86400, 86400)).toEqual([4.5 * 86400, 5.5 * 86400]);
    expect(windowAround(9.9 * 86400, 10 * 86400, 86400)).toEqual([9 * 86400, 10 * 86400]);
    expect(windowAround(5, 100, null)).toEqual([0, 100]);
  });
});
