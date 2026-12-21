// SPDX-License-Identifier: Apache-2.0
/** How the record page reads a patient's observations at the bedside: vital signs, the bedside
 * examinations taken with them (FHIR category `exam`, where an awareness scale is filed, 0.10.1),
 * and the scores and assessments made from them (`survey`, where an early-warning score is filed).
 * A panel that only groups other observations (`hasMember`, no value of its own) is not shown. */
import type { Observation } from "./types";

/** The categories searched, as one FHIR search parameter (a comma is "or"). */
export const BEDSIDE_CATEGORIES = "vital-signs,exam,survey";

/** The search for a patient's bedside observations, newest first. */
export function bedsideSearch(patientId: string, count = 100): Record<string, string> {
  return {
    patient: `Patient/${patientId}`,
    category: BEDSIDE_CATEGORIES,
    _sort: "-date",
    _count: String(count),
  };
}

export function observationValue(o: Observation): string {
  if (o.valueQuantity) return `${o.valueQuantity.value} ${o.valueQuantity.unit ?? ""}`.trim();
  if (o.valueInteger != null) return String(o.valueInteger);
  if (o.valueString) return o.valueString;
  if (o.valueCodeableConcept) {
    return o.valueCodeableConcept.text ?? o.valueCodeableConcept.coding?.[0]?.display ?? "—";
  }
  if (o.component && o.component.length > 0) {
    const values = o.component.map((c) => `${c.valueQuantity?.value ?? "—"}`).join(" / ");
    const unit = o.component[0]?.valueQuantity?.unit;
    return unit ? `${values} ${unit}` : values;
  }
  return "—";
}

export function observationName(o: Observation): string {
  const raw = o.code?.text ?? o.code?.coding?.[0]?.display ?? "—";
  return raw.toLowerCase().includes("blood pressure") ? "Blood pressure" : raw;
}

/** A panel that only groups other observations. */
export function isGroupOnly(o: Observation): boolean {
  return (o.hasMember?.length ?? 0) > 0 && observationValue(o) === "—";
}

/** What is shown, newest first, panels left out. */
export function shownObservations(all: Observation[]): Observation[] {
  return all
    .filter((o) => !isGroupOnly(o))
    .sort((a, b) => (b.effectiveDateTime ?? "").localeCompare(a.effectiveDateTime ?? ""));
}

/** The newest of each kind of observation, newest first: what the summary card shows. */
export function latestOfEach(all: Observation[]): Observation[] {
  const seen = new Set<string>();
  return shownObservations(all).filter((o) => {
    const name = observationName(o);
    if (seen.has(name)) return false;
    seen.add(name);
    return true;
  });
}
