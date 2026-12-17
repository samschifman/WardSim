// SPDX-License-Identifier: Apache-2.0
/** Playing, and where a run opens: the playhead moves at the speed asked, the address follows it
 * about once a second, a clip ends only when played from within it, and a run opens where its
 * link or its snapshot says. */
import { act, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { LiveViewSource } from "./data/live";
import type { ViewSource } from "./data/source";
import { fixtureSource } from "./testing/fixture";
import { formatClock } from "./timeline/clock";
import { Viewer } from "./ViewerPage";

vi.mock("vis-network/standalone", () => ({ Network: class { on() {} destroy() {} } }));

const seen: string[] = [];
function Where() {
  const location = useLocation();
  seen.push(location.search);
  return <div data-testid="where">{location.search}</div>;
}

function open(search: string, source: ViewSource = fixtureSource()) {
  seen.length = 0;
  return render(
    <MemoryRouter initialEntries={[`/viewer/run-fixture${search}`]}>
      <Routes>
        <Route path="/viewer/:run" element={<><Viewer source={source} /><Where /></>} />
      </Routes>
    </MemoryRouter>,
  );
}

/** Playing, and the page settled: everything it loads is in hand (the source is in memory, so
 * what is left is queued work), so the player's timer is the one that will run. A wait for a
 * state, not for a length of time. */
async function playingAndSettled(): Promise<void> {
  await screen.findByRole("button", { name: "Pause" }); // the clip started it
  let last = document.body.innerHTML;
  for (let turn = 0; turn < 200; turn++) {
    await act(async () => {
      await new Promise((r) => setTimeout(r, 0));
    });
    const now = document.body.innerHTML;
    if (now === last) return;
    last = now;
  }
  throw new Error("the page never settled");
}

function tOf(search: string): number {
  return Number(new URLSearchParams(search).get("t"));
}

describe("playing", () => {
  // The player's own clock is faked (its timer and `performance`), so time moves only when the
  // test moves it; the page's loading keeps real timers, and is waited for as a state.
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["setInterval", "clearInterval", "performance"] });
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("moves at the speed asked even when slow, and writes the address about once a second", async () => {
    open("?t=1000&clip=1000-1100&rate=1");
    await playingAndSettled();
    act(() => {
      vi.advanceTimersByTime(2300);
    });
    const t = tOf(screen.getByTestId("where").textContent ?? "");
    expect(t).toBeGreaterThanOrEqual(1001); // not stuck at whole seconds (U7)
    expect(t).toBeLessThanOrEqual(1003);
    const moves = new Set(seen.filter((s) => s.includes("t=")).map(tOf));
    expect(moves.size).toBeLessThanOrEqual(5); // not twenty a second (U8)
  });

  it("plays on past a clip's end when started after it", async () => {
    open("?t=1200&clip=1000-1100&rate=600");
    await playingAndSettled();
    act(() => {
      vi.advanceTimersByTime(1300);
    });
    expect(tOf(screen.getByTestId("where").textContent ?? "")).toBeGreaterThan(1200);
  });
});

describe("where a run opens", () => {
  it("a shared live link at a moment opens at that moment, not at the head", async () => {
    const disk = fixtureSource();
    const index = await disk.index();
    const live = new LiveViewSource({ disk, subscribe: () => () => {} });
    await live.start();
    const t = 2 * 3600;
    open(`?live=1&t=${t}`, live);
    await waitFor(() => expect(screen.getByLabelText("Simulated time")).toHaveTextContent(formatClock(index.start, t)));
  });

  it("a run from a snapshot opens at its start, and never asks for a moment before it", async () => {
    const { fixtureFiles } = await import("./testing/fixture");
    const { MemoryViewSource } = await import("./data/source");
    const files = fixtureFiles();
    const index = files["index.json"] as { keys: number[]; span: Record<string, number> };
    const begin = 3;
    const snapshot: Record<string, unknown> = {};
    for (const [path, body] of Object.entries(files)) {
      const m = /^keys\/(\d+)\.json$/.exec(path);
      if (!m || Number(m[1]) >= begin) snapshot[path] = body;
    }
    snapshot["index.json"] = {
      ...index,
      keys: index.keys.filter((k) => k >= begin),
      span: { ...index.span, simStart: begin * 3600 },
    };
    const source = new MemoryViewSource("run-fixture", snapshot);
    const asked: number[] = [];
    const key = source.key.bind(source);
    source.key = (hour: number) => {
      asked.push(hour);
      return key(hour);
    };
    open("", source);
    await screen.findByLabelText("Simulated time");
    await waitFor(() => expect(asked.length).toBeGreaterThan(0));
    expect(asked.every((h) => h >= begin)).toBe(true);
    expect(screen.queryByRole("alert")).toBeNull();
    expect(Number((screen.getByLabelText("Playhead") as HTMLInputElement).min)).toBe(begin * 3600);
  });
});
