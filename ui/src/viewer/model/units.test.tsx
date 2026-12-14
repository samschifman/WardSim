// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { fixtureSource } from "../testing/fixture";
import { INVENTED_NOW, LAYOUT, inventedTruth } from "../testing/invented";
import { recordBodies, stateAtSeq } from "./reducer";
import { acuityOf, hospitalLine, unitModels } from "./units";

describe("the unit model", () => {
  it("is built for every unit the layout names, from one function", async () => {
    const source = fixtureSource();
    const index = await source.index();
    const layout = (await source.layout())!;
    const state = await stateAtSeq(source, index, index.span.lastSeq);
    const units = unitModels(layout, state.truth, await recordBodies(source, state.record), state.simTime);
    expect(units.map((u) => u.unit)).toEqual(layout.board.map((b) => b.unit));
    const ready = Object.values(state.truth.step ?? {}).filter(
      (s) => (s.status === "ready" || s.status === "queued") && layout.board.some((b) => b.unit === s.unit),
    );
    const subjects = new Set(ready.map((s) => `${s.unit}|${state.truth.case[String(s.case)]?.subject}`));
    expect(units.reduce((n, u) => n + u.waiting.length, 0)).toBe(subjects.size);
  });

  it("shows every part a unit can have", () => {
    const truth = inventedTruth();
    const [alpha, beta] = unitModels(LAYOUT, truth, {}, INVENTED_NOW);
    expect(alpha.waiting).toEqual([{ subject: "p/a/2", kind: "patient", step: "look", waited: 5400 }]);
    expect(beta.heldElsewhere).toEqual([{ subject: "p/a/2", from: "alpha-1", since: null, transit: false }]);
    expect(alpha.onTheirWay).toEqual([{ subject: "p/b/9", from: "beta-1" }]);
    expect(beta.leftLastHour).toEqual([{ subject: "p/b/9", at: INVENTED_NOW - 1200 }]);
    const helpers = alpha.staff.find((r) => r.role === "helper")!;
    expect(helpers.rostered).toBe(2); // the one off shift is not on the roster now
    expect(helpers.absent).toBe(1);
    expect(helpers.dots.find((d) => d.id.endsWith("day-3"))!.late).toBe(true);
    expect(helpers.dots.find((d) => d.id.endsWith("day-1"))!.messages).toBe(2);
    const widgets = alpha.kit.find((k) => k.kind === "widget" && !k.owner)!;
    expect(widgets.label).toBe("Widgets");
    expect([widgets.free, widgets.outOfService]).toEqual([1, 1]);
    expect(beta.kit[0].owner).toBe("alpha-1"); // borrowed in
    expect(alpha.askedOfOthers).toEqual([
      { service: "fetching", count: 1, oldest: 3600, standIn: false },
      { service: "guessing", count: 1, oldest: 600, standIn: true },
    ]);
    expect(beta.askedOfThis.map((a) => a.service)).toEqual(["fetching"]);
    expect(alpha.kinds[0].places.map((p) => p.staffed)).toEqual([true, false]);
    expect(beta.kinds[0].places[0].reserved).toBe(true);
    expect(acuityOf(LAYOUT, truth, "p/a/1")).toBe("2");
  });

  it("gives the hospital line as counts", () => {
    expect(hospitalLine(inventedTruth(), INVENTED_NOW)).toEqual({
      inBuilding: 3,
      arrivedLastHour: 1,
      movingBetweenUnits: 2,
      placesFree: 1, // the other free one is not staffed
      staffAbsent: 1,
    });
  });
});

describe("U13: a place's own work waiting", () => {
  it("is shown as the place, not as a patient not registered yet", async () => {
    const { render, screen } = await import("@testing-library/react");
    const { Token } = await import("../board/marks");
    const picked: string[] = [];
    render(<Token subject="alpha-1/room-2" kind="place" acuity={null} waited={60} onSelect={(s) => picked.push(s)} />);
    const token = screen.getByRole("button");
    expect(token.getAttribute("aria-label")).toMatch(/^place alpha-1\/room-2/);
    token.click();
    expect(picked).toEqual(["place:alpha-1/room-2"]);
  });
});
