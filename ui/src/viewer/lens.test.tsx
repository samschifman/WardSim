// SPDX-License-Identifier: Apache-2.0
/** Under the Record lens nothing on screen comes from the truth (H53): each view is drawn from an
 * index whose truth has been emptied, and is the same. */
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { MemoryViewSource } from "./data/source";
import type { LogEntry, ViewKey } from "./model/types";
import { fixtureFiles } from "./testing/fixture";
import { Viewer } from "./ViewerPage";

vi.mock("vis-network/standalone", () => ({ Network: class { on() {} destroy() {} } }));

/** The same index with nothing true left in it: empty keys, and no truth entries in the chunks. */
function withoutTruth(): MemoryViewSource {
  const files = structuredClone(fixtureFiles());
  for (const [path, body] of Object.entries(files)) {
    if (path.startsWith("keys/")) (body as ViewKey).truth = {};
    if (path.startsWith("chunks/")) files[path] = (body as LogEntry[]).filter((e) => e.kind !== "truth");
  }
  return new MemoryViewSource("run-fixture", files);
}

async function stage(source: MemoryViewSource, search: string): Promise<string> {
  const view = render(
    <MemoryRouter initialEntries={[`/viewer/run-fixture${search}`]}>
      <Routes><Route path="/viewer/:run" element={<Viewer source={source} />} /></Routes>
    </MemoryRouter>,
  );
  await screen.findByLabelText("Simulated time");
  await waitFor(() => expect(document.querySelector(".viewer-lens-line")).not.toBeNull());
  await new Promise((r) => setTimeout(r, 80));
  const html = document.querySelector(".viewer-stage")!.innerHTML;
  view.unmount();
  return html;
}

const T = 5 * 3600 + 30 * 60;

describe("the Record lens", () => {
  for (const view of ["board", "patients", "staff", "equipment", "requests", "activity", "agents"]) {
    it(`draws the ${view} view from the record alone`, async () => {
      const search = `?t=${T}&lens=record${view === "board" ? "" : `&view=${view}`}`;
      const whole = await stage(new MemoryViewSource("run-fixture", fixtureFiles()), search);
      const empty = await stage(withoutTruth(), search);
      expect(whole.length).toBeGreaterThan(200);
      expect(empty).toBe(whole);
    });
  }

  it("says which lens is on, and marks where the record differs under Difference", async () => {
    const html = await stage(new MemoryViewSource("run-fixture", fixtureFiles()), `?t=${T}&lens=difference`);
    expect(html).toContain("Where they differ");
  });
});
