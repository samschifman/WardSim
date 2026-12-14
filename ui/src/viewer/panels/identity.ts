// SPDX-License-Identifier: Apache-2.0
/** Who a patient, a member of staff or a device is — read from the record, and nowhere else
 * (rule 4). Until the record holds it, they are not registered yet. */
import type { FhirResource } from "../model/types";

export interface PatientIdentity {
  name: string;
  birthDate: string | null;
  age: number | null;
  recordNumber: string | null;
  sex: string | null;
}

type HumanName = { family?: string; given?: string[]; text?: string };

export function nameOf(resource: FhirResource | null | undefined): string | null {
  const names = resource?.name as HumanName[] | string | undefined;
  if (typeof names === "string") return names;
  const first = Array.isArray(names) ? names[0] : undefined;
  if (!first) return null;
  if (first.text) return first.text;
  const given = (first.given ?? []).join(" ");
  return [given, first.family].filter(Boolean).join(" ") || null;
}

/** Whole years between a birth date and the simulated moment. */
export function ageAt(birthDate: string, at: Date): number {
  const born = new Date(`${birthDate}T00:00:00Z`);
  let years = at.getUTCFullYear() - born.getUTCFullYear();
  const before = at.getUTCMonth() < born.getUTCMonth() || (at.getUTCMonth() === born.getUTCMonth() && at.getUTCDate() < born.getUTCDate());
  if (before) years -= 1;
  return years;
}

export function patientIdentity(resource: FhirResource | null | undefined, at: Date | null): PatientIdentity | null {
  const name = nameOf(resource);
  if (!resource || !name) return null;
  const birthDate = typeof resource.birthDate === "string" ? resource.birthDate : null;
  const identifiers = (resource.identifier ?? []) as { type?: { coding?: { code?: string }[] }; value?: string }[];
  const mr = identifiers.find((i) => i.type?.coding?.some((c) => c.code === "MR"));
  return {
    name,
    birthDate,
    age: birthDate && at ? ageAt(birthDate, at) : null,
    recordNumber: mr?.value ?? null,
    sex: typeof resource.gender === "string" ? resource.gender : null,
  };
}

export function deviceName(resource: FhirResource | null | undefined): string | null {
  const names = resource?.deviceName as { name?: string }[] | undefined;
  return names?.[0]?.name ?? null;
}

/** A person's designator, from their id: their role and the short code of their shift place —
 * "day-4" of a role is the fourth on the day shift (VIEWER_DESIGN §4.4). */
export function designator(personId: string): string {
  const parts = personId.split("/");
  return parts.length >= 3 ? `${parts[parts.length - 2]} ${parts[parts.length - 1]}` : personId;
}
