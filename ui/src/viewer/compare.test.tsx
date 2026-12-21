// SPDX-License-Identifier: Apache-2.0
/** Comparing two runs: a run that cannot be opened is said, and runs from a snapshot play from
 * their start. */
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { Compare } from "./ComparePage";
import { MemoryViewSource } from "./data/source";
import { compareMoment } from "./model/compare";
import { formatClock } from "./timeline/clock";
import { fixtureFiles, fixtureSource } from "./testing/fixture";

vi.mock("vis-network/standalone", () => ({ Network: class { on() {} destroy() {} } }));

function compare(a: MemoryViewSource, b: MemoryViewSource) {
  render(
    <MemoryRouter initialEntries={["/compare/a/b"]}>
      <Routes><Route path="/compare/:a/:b" element={<Compare a={a} b={b} />} /></Routes>
    </MemoryRouter>,
  );
}

describe("comparing two runs", () => {
  it("says so when a run cannot be opened, rather than opening for ever", async () => {
    compare(fixtureSource(), new MemoryViewSource("no-such-run", {}));
    expect(await screen.findByRole("alert")).toHaveTextContent("no-such-run");
  });

  it("plays two runs from a snapshot from their start, not from zero", async () => {
    const begin = 3;
    const snapshotOf = (name: string) => {
      const files = fixtureFiles();
      const index = files["index.json"] as { keys: number[]; span: Record<string, number> };
      const kept: Record<string, unknown> = {};
      for (const [path, body] of Object.entries(files)) {
        const m = /^keys\/(\d+)\.json$/.exec(path);
        if (!m || Number(m[1]) >= begin) kept[path] = body;
      }
      kept["index.json"] = { ...index, keys: index.keys.filter((k) => k >= begin), span: { ...index.span, simStart: begin * 3600 } };
      return new MemoryViewSource(name, kept);
    };
    compare(snapshotOf("run-a"), snapshotOf("run-b"));
    const playhead = (await screen.findByLabelText("Playhead")) as HTMLInputElement;
    screen.getByRole("button", { name: "Play" }).click();
    await waitFor(() => expect(Number(playhead.value)).toBeGreaterThan(begin * 3600));
  });
});

describe("the compare page's clock", () => {
  it("reads the runs' own first moment, not the warm-up's, as a single run does (U9)", async () => {
    // A run from a warm-up begins at its snapshot: the playhead at zero is the run's start.
    const begin = 3;
    const fromSnapshot = (name: string) => {
      const files = fixtureFiles();
      const index = files["index.json"] as { keys: number[]; span: Record<string, number>; start: string };
      return { files: { ...files, "index.json": { ...index, span: { ...index.span, simStart: begin * 3600 } } }, start: index.start, name };
    };
    const a = fromSnapshot("run-a");
    const b = fromSnapshot("run-b");
    compare(new MemoryViewSource(a.name, a.files), new MemoryViewSource(b.name, b.files));
    const clock = await screen.findByLabelText("Simulated time");
    expect(clock.textContent?.replace(/\s+/g, " ")).toBe(formatClock(a.start, begin * 3600));
    // A and B are named in the bar, each a link to that run alone (both are the fixture's run).
    const run = (a.files["index.json"] as unknown as { run: string }).run;
    const links = screen.getAllByRole("link", { name: run });
    expect(links).toHaveLength(2);
    for (const link of links) expect(link).toHaveAttribute("href", `/viewer/${run}`);
  });

  it("keeps the playhead within the runs' span", () => {
    expect(compareMoment(0, 10800, 21600)).toBe(10800);
    expect(compareMoment(30000, 10800, 21600)).toBe(21600);
    expect(compareMoment(15000, 10800, 21600)).toBe(15000);
  });
});
