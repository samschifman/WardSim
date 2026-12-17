// SPDX-License-Identifier: Apache-2.0
/** Names as the playhead's pointers say: each state is named from the body it points at, going
 * back as well as forward, not from the first body read. */
import { describe, expect, it } from "vitest";

import { stateAtSeq } from "../model/reducer";
import type { FhirResource } from "../model/types";
import { fixtureSource } from "../testing/fixture";
import { locations } from "./names";

describe("names of places", () => {
  it("gives the body each state points at, not the first one read", async () => {
    const source = fixtureSource();
    const index = await source.index();
    // A Location written more than once in the fixture.
    const writes = new Map<string, number[]>();
    for (const [hour] of index.hours) {
      for (const e of await source.chunk(hour)) {
        const a = e.payload?.address;
        if (e.kind === "record" && typeof a === "string" && a.startsWith("Location/")) writes.set(a, [...(writes.get(a) ?? []), e.seq]);
      }
    }
    const [address, seqs] = [...writes].find(([, s]) => s.length >= 2)!;
    const known = new Map<string, FhirResource>();
    const early = await locations(source, (await stateAtSeq(source, index, seqs[0])).record, known);
    const late = await locations(source, (await stateAtSeq(source, index, seqs[1])).record, known);
    const again = await locations(source, (await stateAtSeq(source, index, seqs[0])).record, known);
    expect(again[address]).toEqual(early[address]);
    expect(late[address]).not.toBe(early[address]);
  });
});
