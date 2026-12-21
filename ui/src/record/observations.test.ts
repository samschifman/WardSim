// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { bedsideSearch, latestOfEach, observationValue, shownObservations } from "./observations";
import type { Observation } from "./types";

const panel: Observation = {
  resourceType: "Observation",
  id: "panel",
  code: { coding: [{ display: "Vital signs panel" }] },
  hasMember: [{ reference: "Observation/hr" }],
  effectiveDateTime: "2027-03-01T04:00:00Z",
};
const score = (id: string, value: number, at: string): Observation => ({
  resourceType: "Observation",
  id,
  code: { text: "A warning score", coding: [{ display: "Early warning score" }] },
  valueInteger: value,
  effectiveDateTime: at,
});
const pulse: Observation = {
  resourceType: "Observation",
  id: "hr",
  code: { coding: [{ display: "Heart rate" }] },
  valueQuantity: { value: 104, unit: "beats/minute" },
  effectiveDateTime: "2027-03-01T04:00:00Z",
};

describe("a patient's bedside observations", () => {
  it("searches bedside examinations, scores and assessments as well as vital signs, newest first", () => {
    expect(bedsideSearch("p1")).toMatchObject({ patient: "Patient/p1", category: "vital-signs,exam,survey", _sort: "-date" });
  });

  it("reads a whole-number value", () => {
    expect(observationValue(score("s", 7, "2027-03-01T04:00:00Z"))).toBe("7");
    expect(observationValue(score("s", 0, "2027-03-01T04:00:00Z"))).toBe("0");
  });

  it("leaves out a panel that only groups other observations", () => {
    expect(shownObservations([panel, pulse]).map((o) => o.id)).toEqual(["hr"]);
  });

  it("summarises with the newest of each kind", () => {
    const latest = latestOfEach([score("old", 3, "2027-03-01T00:00:00Z"), pulse, score("new", 5, "2027-03-01T04:00:00Z")]);
    expect(latest.map((o) => o.id).sort()).toEqual(["hr", "new"]);
  });
});
