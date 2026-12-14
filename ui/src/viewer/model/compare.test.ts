// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { MemoryViewSource } from "../data/source";
import { fixtureFiles } from "../testing/fixture";
import type { LogEntry, ViewIndex } from "./types";
import { firstDivergence, patientForPatient } from "./compare";

describe("two runs side by side", () => {
  it("find no divergence in a run against itself", async () => {
    const a = new MemoryViewSource("a", fixtureFiles());
    const b = new MemoryViewSource("b", fixtureFiles());
    expect(await firstDivergence(a, await a.index(), b, await b.index())).toBeNull();
  });

  it("find the first moment two runs differ", async () => {
    const files = structuredClone(fixtureFiles());
    const chunk = files["chunks/3.json"] as LogEntry[];
    const k = chunk.findIndex((e) => e.kind === "truth" && e.payload.entityKind === "place");
    const changed = structuredClone(chunk[k]);
    (changed.payload.after as Record<string, unknown>).status = "something else";
    chunk[k] = changed;
    const a = new MemoryViewSource("a", fixtureFiles());
    const b = new MemoryViewSource("b", files);
    const found = await firstDivergence(a, (await a.index()) as ViewIndex, b, await b.index());
    expect(found?.seqA).toBe(chunk[k].seq);
    expect(found?.simTime).toBe(chunk[k].simTime);
  });

  it("U22: find two runs differing only in when a thing happened", async () => {
    const files = structuredClone(fixtureFiles());
    const chunk = files["chunks/3.json"] as LogEntry[];
    const k = chunk.findIndex((e) => e.kind === "truth" && e.payload.entityKind === "place");
    chunk[k] = { ...structuredClone(chunk[k]), simTime: chunk[k].simTime + 600 }; // ten minutes later
    const a = new MemoryViewSource("a", fixtureFiles());
    const b = new MemoryViewSource("b", files);
    const found = await firstDivergence(a, await a.index(), b, await b.index());
    expect(found).not.toBeNull();
    expect(found?.seqA).toBe(chunk[k].seq);
  });

  it("set each patient beside the same patient", () => {
    const place = (id: string, owner: string | null) => ({ id, unit: "u", place_kind: "k", owner, status: owner ? "held" : "free" });
    const a = { patient: { p1: { id: "p1", unit: "u" } }, case: { c1: { id: "c1", subject: "p1", status: "active" } }, place: { "u/a": place("u/a", "c1") } };
    const b = { patient: { p1: { id: "p1", unit: "u" }, p2: { id: "p2", unit: "v" } }, case: {}, place: {} };
    expect(patientForPatient(a, b)).toEqual([
      { id: "p1", a: "u/a", b: "u", differs: true },
      { id: "p2", a: null, b: "v", differs: true },
    ]);
  });
});
