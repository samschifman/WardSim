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

/** The same index with nothing true left in it: empty keys, and no truth in the chunks but the bare
 * fact that something left — kind and id, nothing of what it was. That fact is what format 2 drops a
 * departed patient's record pointers on, so the state holds the record of who is in the hospital. */
function withoutTruth(): MemoryViewSource {
  const files = structuredClone(fixtureFiles());
  for (const [path, body] of Object.entries(files)) {
    if (path.startsWith("keys/")) (body as ViewKey).truth = {};
    if (path.startsWith("chunks/")) {
      files[path] = (body as LogEntry[]).flatMap((e) => {
        if (e.kind !== "truth") return [e];
        if (e.payload.after != null || typeof e.payload.entityKind !== "string") return [];
        return [{ ...e, payload: { entityKind: e.payload.entityKind, entityId: e.payload.entityId, after: null } }];
      });
    }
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
    // A place whose Location says otherwise is marked, and says what the record says (U20).
    const files = structuredClone(fixtureFiles());
    for (const [path, body] of Object.entries(files)) {
      if (!path.startsWith("record/")) continue;
      for (const resource of Object.values(body as Record<string, Record<string, unknown>>)) {
        if (resource.resourceType === "Location" && resource.operationalStatus) {
          resource.operationalStatus = { system: "http://terminology.hl7.org/CodeSystem/v2-0116", code: "K" };
        }
      }
    }
    const marked = await stage(new MemoryViewSource("run-fixture", files), `?t=${T}&lens=difference`);
    expect(marked).toContain("differs");
    expect(marked).toContain("the record says K");
  });
});
