// SPDX-License-Identifier: Apache-2.0
import type { FhirResource } from "../../fhir/useFhirSearch";

export interface HumanName {
  given?: string[];
  family?: string;
  use?: string;
}

export interface Patient extends FhirResource {
  name?: HumanName[];
  gender?: string;
  birthDate?: string;
  identifier?: { system?: string; value?: string }[];
  maritalStatus?: { text?: string };
}

export interface Condition extends FhirResource {
  code?: { text?: string; coding?: { display?: string; code?: string }[] };
  clinicalStatus?: { coding?: { code?: string }[] };
  onsetDateTime?: string;
}

export interface Observation extends FhirResource {
  code?: { text?: string; coding?: { display?: string }[] };
  valueQuantity?: { value?: number; unit?: string };
  valueInteger?: number;
  valueString?: string;
  valueCodeableConcept?: { text?: string; coding?: { display?: string }[] };
  hasMember?: { reference?: string }[];
  effectiveDateTime?: string;
  category?: { coding?: { code?: string }[] }[];
  component?: {
    code?: { coding?: { display?: string }[] };
    valueQuantity?: { value?: number; unit?: string };
  }[];
  referenceRange?: {
    low?: { value?: number; unit?: string };
    high?: { value?: number; unit?: string };
  }[];
}

export interface Appointment extends FhirResource {
  status?: string;
  start?: string;
  end?: string;
  description?: string;
  serviceType?: { text?: string; coding?: { display?: string }[] }[];
}

export interface Device extends FhirResource {
  type?: { text?: string; coding?: { display?: string }[] };
  status?: string;
  manufacturer?: string;
}

export interface AllergyIntolerance extends FhirResource {
  code?: { text?: string; coding?: { display?: string; code?: string }[] };
  type?: string;
  category?: string[];
  criticality?: string;
  clinicalStatus?: { coding?: { code?: string }[] };
  reaction?: {
    manifestation?: { text?: string; coding?: { display?: string }[] }[];
    severity?: string;
  }[];
}

export interface MedicationRequest extends FhirResource {
  status?: string;
  medicationCodeableConcept?: {
    text?: string;
    coding?: { display?: string; code?: string }[];
  };
  dosageInstruction?: { text?: string }[];
  authoredOn?: string;
}

export interface Immunization extends FhirResource {
  status?: string;
  vaccineCode?: { text?: string; coding?: { display?: string }[] };
  occurrenceDateTime?: string;
}

export interface Procedure extends FhirResource {
  status?: string;
  code?: { text?: string; coding?: { display?: string }[] };
  performedDateTime?: string;
  performedPeriod?: { start?: string; end?: string };
}

export function formatName(patient: Patient): string {
  const n = patient.name?.[0];
  if (!n) return "Unknown";
  return `${n.given?.join(" ") ?? ""} ${n.family ?? ""}`.trim();
}

export function formatAge(birthDate?: string): string {
  if (!birthDate) return "";
  const diff = Date.now() - new Date(birthDate).getTime();
  return `${Math.floor(diff / 31557600000)}y`;
}

export function getMrn(patient: Patient): string {
  return patient.identifier?.[0]?.value ?? "—";
}

export function getCodeDisplay(resource: {
  code?: { text?: string; coding?: { display?: string }[] };
}): string {
  return (
    resource.code?.text ?? resource.code?.coding?.[0]?.display ?? "—"
  );
}
