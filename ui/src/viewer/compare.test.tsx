// SPDX-License-Identifier: Apache-2.0
/** Comparing two runs: a run that cannot be opened is said, and runs from a snapshot play from
 * their start. */
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { Compare } from "./ComparePage";
import { MemoryViewSource } from "./data/source";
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
