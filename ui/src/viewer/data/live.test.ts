// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it, vi } from "vitest";

import { recordBodies, stateAtSeq } from "../model/reducer";
import type { LogEntry, ViewIndex } from "../model/types";
import { fixtureFiles, fixtureSource } from "../testing/fixture";
import { LiveViewSource, type Streamed } from "./live";
import { MemoryViewSource } from "./source";

/** The fixture as a run three hours in: the partial index on disk, and every later entry to come
 * down the stream, which the API sends complete and in order from where the disk stops (A7). */
async function aRunInProgress() {
  const full = fixtureSource();
  const index = await full.index();
  const files = fixtureFiles();
  const joinHour = 3;
  const closed = index.hours.filter((h) => h[0] < joinHour);
  const partial: Record<string, unknown> = {};
  for (const [path, body] of Object.entries(files)) {
    const m = /^(keys|chunks|record)\/(\d+)\.json$/.exec(path);
    if (!m || Number(m[2]) < joinHour) partial[path] = body;
  }
  const lastClosed = closed[closed.length - 1][2];
  partial["index.json"] = {
    ...(files["index.json"] as ViewIndex),
    hours: closed,
    keys: index.keys.filter((k) => k < joinHour),
    span: { ...index.span, lastSeq: lastClosed },
    live: true,
  };
  const later: Streamed[] = [];
  for (const [h] of index.hours.filter((row) => row[0] >= joinHour)) {
    const rec = await full.record(h);
    for (const entry of await full.chunk(h)) {
      later.push({ entry, body: entry.kind === "record" ? rec[String(entry.seq)] : undefined });
    }
  }
  return { full, index, later, files, partial, lastClosed, disk: new MemoryViewSource("run-fixture", partial) };
}

function follow() {
  const asked: number[] = [];
  let push: ((m: Streamed) => void) | null = null;
  const subscribe = (after: number, on: (m: Streamed) => void) => {
    asked.push(after);
    push = on;
    return () => {};
  };
  return { asked, subscribe, push: (m: Streamed) => push!(m) };
}

describe("a run watched live", () => {
  it("ends where a fresh open of the finished run does", async () => {
    const { full, index, later, disk, lastClosed } = await aRunInProgress();
    const stream = follow();
    const live = new LiveViewSource({ disk, subscribe: stream.subscribe });
    await live.start();
    // It follows the stream from the last entry the disk holds (A1).
    expect(stream.asked).toEqual([lastClosed]);
    for (const m of later) stream.push(m);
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
    const { full, index, later, disk } = await aRunInProgress();
    const stream = follow();
    const live = new LiveViewSource({ disk, subscribe: stream.subscribe });
    let grew = 0;
    live.onChange(() => grew++);
    await live.start();
    for (const m of later) stream.push(m);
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
    const { full, index, later, files, partial, disk } = await aRunInProgress();
    const stream = follow();
    const live = new LiveViewSource({ disk, subscribe: stream.subscribe });
    await live.start();
    // Every third entry is lost on the way (the API fills such gaps; the viewer copes anyway).
    later.forEach((m, i) => i % 3 !== 1 && stream.push(m));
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

  it("closed while it is joining, never subscribes (R1-14)", async () => {
    const { disk } = await aRunInProgress();
    const stream = follow();
    const live = new LiveViewSource({ disk, subscribe: stream.subscribe });
    const joining = live.start();
    live.close(); // the viewer is left while the index is still being read
    await joining;
    expect(stream.asked).toEqual([]);
  });
});
