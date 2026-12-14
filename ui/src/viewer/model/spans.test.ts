// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { byDay, spansOf } from "./spans";
import type { LogEntry } from "./types";

const change = (t: number, status: string | null): LogEntry => ({
  seq: t,
  simTime: t,
  kind: "truth",
  payload: { entityKind: "person", entityId: "x", after: status ? { status } : null },
});

describe("spans of a status", () => {
  it("joins repeats and ends at the moment asked", () => {
    const entries = [change(0, "free"), change(100, "busy"), change(150, "busy"), change(300, "free")];
    expect(spansOf(entries, "person", "x", (a) => String(a.status), 500)).toEqual([
      { from: 0, to: 100, status: "free" },
      { from: 100, to: 300, status: "busy" },
      { from: 300, to: 500, status: "free" },
    ]);
  });

  it("cuts spans into days", () => {
    const days = byDay([{ from: 80000, to: 100000, status: "busy" }]);
    expect(days).toEqual([
      { day: 0, spans: [{ from: 80000, to: 86400, status: "busy" }] },
      { day: 1, spans: [{ from: 86400, to: 100000, status: "busy" }] },
    ]);
  });
});
