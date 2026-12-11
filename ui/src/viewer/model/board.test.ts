// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { fixtureSource } from "../testing/fixture";
import { boardModel } from "./board";
import { recordBodies, stateAtSeq } from "./reducer";

describe("the board model", () => {
  it("draws every unit the layout names with its places and their holders", async () => {
    const source = fixtureSource();
    const index = await source.index();
    const layout = await source.layout();
    expect(layout).not.toBeNull();
    const state = await stateAtSeq(source, index, index.span.lastSeq);
    const panels = boardModel(layout!, state.truth, await recordBodies(source, state.record));
    expect(panels.map((p) => p.unit)).toEqual(layout!.board.map((b) => b.unit));
    const cells = panels.flatMap((p) => p.kinds.flatMap((k) => k.places));
    expect(cells.length).toBe(Object.keys(state.truth.place).length);
    const held = cells.filter((c) => c.status === "held");
    for (const cell of held) {
      expect(cell.holder).toBeTruthy();
    }
    // Names come from the record's Locations.
    expect(cells.some((c) => c.name !== c.id.split("/").pop())).toBe(true);
  });
});
