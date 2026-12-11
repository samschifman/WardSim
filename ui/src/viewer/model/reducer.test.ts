// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { expectedStates, fixtureSource } from "../testing/fixture";
import { hourHolding, recordBodies, stateAtSeq, stateAtTime } from "./reducer";

function withoutEmpty(truth: Record<string, Record<string, unknown>>) {
  return Object.fromEntries(Object.entries(truth).filter(([, v]) => Object.keys(v).length > 0));
}

describe("the reducer", () => {
  it("agrees with the Python reference reducer at every expected entry", async () => {
    const source = fixtureSource();
    const index = await source.index();
    const expected = expectedStates();
    expect(Object.keys(expected).length).toBe(5);
    for (const [seq, want] of Object.entries(expected)) {
      const state = await stateAtSeq(source, index, Number(seq));
      expect(withoutEmpty(state.truth)).toEqual(want.truth);
      expect(await recordBodies(source, state.record)).toEqual(want.record);
    }
  });

  it("finds the hour holding a sequence number", async () => {
    const index = await fixtureSource().index();
    const [hour, first, last] = index.hours[2];
    expect(hourHolding(index, first)).toBe(hour);
    expect(hourHolding(index, last)).toBe(hour);
  });

  it("gives the same state for a time as for the last entry at or before it", async () => {
    const source = fixtureSource();
    const index = await source.index();
    const atTime = await stateAtTime(source, index, 2.5 * 3600);
    const atSeq = await stateAtSeq(source, index, atTime.seq);
    expect(atTime.truth).toEqual(atSeq.truth);
    expect(atTime.record).toEqual(atSeq.record);
    expect(atTime.simTime).toBe(2.5 * 3600);
  });
});
