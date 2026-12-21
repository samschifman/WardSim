// SPDX-License-Identifier: Apache-2.0
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { Entity, LogEntry } from "../model/types";
import { PatientClinical } from "./Clinical";

function trigger(seq: number, why: string, score: number): LogEntry {
  return { seq, simTime: seq * 3600, kind: "truth", payload: { event: "trigger", subject: "x", why, score, threshold: 7 } };
}

describe("a patient's calls, reviews and concerns", () => {
  it("says a trigger set off by a worry was short of the calling total, not that it reached it", () => {
    const patient = { id: "x", unit: "u-1" } as unknown as Entity;
    render(
      <PatientClinical
        patient={patient}
        history={[trigger(1, "worry", 4), trigger(2, "number", 7)]}
        layout={null}
        t={3 * 3600}
        start="2027-03-01T00:00:00+00:00"
        lens="truth"
      />,
    );
    const lines = screen.getAllByRole("listitem").map((li) => li.textContent ?? "");
    const worry = lines.find((l) => l.includes("at 4"));
    const number = lines.find((l) => l.includes("at 7"));
    expect(worry).toContain("a worry short of the calling total");
    expect(worry).not.toContain("reached the calling total");
    expect(number).toContain("reached the calling total");
  });
});
