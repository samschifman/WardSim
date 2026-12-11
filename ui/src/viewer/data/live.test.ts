// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it, vi } from "vitest";

import { recordBodies, stateAtSeq } from "../model/reducer";
import type { FhirResource, LogEntry, ViewIndex } from "../model/types";
import { fixtureFiles, fixtureSource } from "../testing/fixture";
import { type LiveKey, LiveViewSource, type Streamed } from "./live";
import { MemoryViewSource } from "./source";

/** The fixture as a run three hours in: the partial index on disk, the state at a moment in the
 * fourth hour, and every later entry to come down the stream. */
async function aRunInProgress() {
  const full = fixtureSource();
  const index = await full.index();
  const files = fixtureFiles();
  const joinHour = 3;
  const [, first, last] = index.hours.find((h) => h[0] === joinHour)!;
  const joinSeq = Math.floor((first + last) / 2);
  const partial: Record<string, unknown> = {};
  for (const [path, body] of Object.entries(files)) {
    const m = /^(keys|chunks|record)\/(\d+)\.json$/.exec(path);
    if (!m || Number(m[2]) < joinHour) partial[path] = body;
  }
  partial["index.json"] = {
    ...(files["index.json"] as ViewIndex),
    hours: index.hours.filter((h) => h[0] < joinHour),
    keys: index.keys.filter((k) => k < joinHour),
    live: true,
  };
  const at = await stateAtSeq(full, index, joinSeq);
  const pending: Record<string, FhirResource> = {};
  const bodies = await full.record(joinHour);
  for (const [, [h, seq]] of Object.entries(at.record)) if (h === joinHour) pending[String(seq)] = bodies[String(seq)];
  const key: LiveKey = { hour: joinHour, seq: joinSeq, simTime: at.simTime, truth: at.truth, record: at.record, pending };
  const later: Streamed[] = [];
  for (const [h] of index.hours.filter((row) => row[0] >= joinHour)) {
    const rec = await full.record(h);
    for (const entry of await full.chunk(h)) {
      later.push({ entry, body: entry.kind === "record" ? rec[String(entry.seq)] : undefined });
    }
  }
  return { full, index, key, later, files, partial, disk: new MemoryViewSource("run-fixture", partial) };
}

describe("a run watched live", () => {
  it("ends where a fresh open of the finished run does", async () => {
    const { full, index, key, later, disk } = await aRunInProgress();
    let push: ((m: Streamed) => void) | null = null;
    const live = new LiveViewSource({ disk, now: async () => key, subscribe: (on) => ((push = on), () => {}) });
    // Something streams before the state now arrives: it is kept, then sorted out by seq.
    const started = live.start();
    push!(later[0]);
    await started;
    for (const m of later.slice(1)) push!(m);
    const liveIndex = await live.index();
    expect(liveIndex.span.lastSeq).toBe(index.span.lastSeq);
    expect(liveIndex.live).toBe(true);
    const mine = await stateAtSeq(live, liveIndex, liveIndex.span.lastSeq);
    const theirs = await stateAtSeq(full, index, index.span.lastSeq);
    const strip = (t: Record<string, Record<string, unknown>>) => Object.fromEntries(Object.entries(t).filter(([, v]) => Object.keys(v).length));
    expect(strip(mine.truth)).toEqual(strip(theirs.truth));
    expect(await recordBodies(live, mine.record)).toEqual(await recordBodies(full, theirs.record));
  });

  it("can be pulled back to an hour already written, and returned to now", async () => {
    const { full, index, key, later, disk } = await aRunInProgress();
    let push: ((m: Streamed) => void) | null = null;
    const live = new LiveViewSource({ disk, now: async () => key, subscribe: (on) => ((push = on), () => {}) });
    let grew = 0;
    live.onChange(() => grew++);
    await live.start();
    for (const m of later) push!(m);
    expect(grew).toBeGreaterThan(later.length / 2);
    const liveIndex = await live.index();
    const back = index.hours[1][2];
    expect((await stateAtSeq(live, liveIndex, back)).truth).toEqual((await stateAtSeq(full, index, back)).truth);
    const entries: LogEntry[] = await live.chunk(index.hours[index.hours.length - 1][0]);
    expect(entries.length).toBeGreaterThan(0);
  });
});


describe("a stream that drops entries", () => {
  it("is put right by the hours the disk has closed, and by the finished index", async () => {
    const { full, index, key, later, files, partial, disk } = await aRunInProgress();
    let push: ((m: Streamed) => void) | null = null;
    const live = new LiveViewSource({ disk, now: async () => key, subscribe: (on) => ((push = on), () => {}) });
    await live.start();
    // Every third entry is lost on the way.
    later.forEach((m, i) => i % 3 !== 1 && push!(m));
    // The run finishes: the disk now holds the finished index.
    for (const [path, body] of Object.entries(files)) partial[path] = body;
    const clock = vi.spyOn(Date, "now").mockReturnValue(Date.now() + 60_000);
    const liveIndex = await live.index();
    clock.mockRestore();
    expect(liveIndex.live).toBeFalsy();
    const mine = await stateAtSeq(live, liveIndex, liveIndex.span.lastSeq);
    const theirs = await stateAtSeq(full, index, index.span.lastSeq);
    expect(mine.truth).toEqual(theirs.truth);
    expect(await recordBodies(live, mine.record)).toEqual(await recordBodies(full, theirs.record));
  });
});
