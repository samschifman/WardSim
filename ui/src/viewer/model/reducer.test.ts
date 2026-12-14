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

describe("U20: after the review of part 2", () => {
  it("names a long id as the engine does, digest and all", async () => {
    const { recordId } = await import("./board");
    // From wardsim_record.ids.fhir_id, run on the same id.
    expect(recordId("population-with-a-long-name/emergency-arrivals-from-the-county/123456789/step-x")).toBe(
      "population-with-a-long-name-emergency-arrivals-from-t-f726f397df",
    );
  });

  it("gives the same state from any key, going back and forward, and on a key hour", async () => {
    const { applyEntry, stateAtSeq } = await import("./reducer");
    const source = fixtureSource();
    const index = await source.index();
    // The reference: every entry applied from the start, no keys.
    const all: { seq: number; hour: number; entry: Parameters<typeof applyEntry>[0] }[] = [];
    for (const [hour] of index.hours) for (const entry of await source.chunk(hour)) all.push({ seq: entry.seq, hour, entry });
    const replay = (seq: number) => {
      const t: Record<string, Record<string, unknown>> = {};
      const r: Record<string, [number, number, (string | null)?]> = {};
      for (const a of all) {
        if (a.seq > seq) break;
        applyEntry(a.entry, t as never, r, a.hour);
      }
      return { t, r };
    };
    const strip = (x: Record<string, Record<string, unknown>>) => Object.fromEntries(Object.entries(x).filter(([, v]) => Object.keys(v).length));
    const firstOfKeyHours = index.keys.map((k) => index.hours.find((h) => h[0] === k)?.[1]).filter((s): s is number => s != null);
    const late = all[all.length - 1].seq;
    for (const seq of [late, ...firstOfKeyHours, Math.floor(late / 2), firstOfKeyHours[1] - 1, late]) {
      const got = await stateAtSeq(source, index, seq);
      const want = replay(seq);
      expect(strip(got.truth as never)).toEqual(strip(want.t));
      expect(got.record).toEqual(want.r);
      expect(got.seq).toBe(seq);
    }
  });
});
