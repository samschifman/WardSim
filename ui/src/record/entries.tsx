// SPDX-License-Identifier: Apache-2.0
/** What each kind of resource on a patient's chart says, in four parts — when, what, its status,
 * and a detail — so every section is one table and every summary card one list (0.10.1). Words
 * come from the record only: its text, its display, its own times. */
import type { ReactNode } from "react";

import type { FhirResource } from "../fhir/useFhirSearch";
import { RefLink } from "./Frame";
import { BEDSIDE_CATEGORIES } from "./observations";
import { type Concept, codeWords, conceptWords, recordTime } from "./words";

type R = FhirResource & Record<string, unknown>;
type Ref = { reference?: string; display?: string };

function concept(v: unknown): Concept | undefined {
  return v && typeof v === "object" ? (v as Concept) : undefined;
}
function first<T>(v: unknown): T | undefined {
  return Array.isArray(v) ? (v[0] as T) : undefined;
}
function str(v: unknown): string {
  return typeof v === "string" ? v : "";
}

/** A reading's unit, for its row's label: "breaths/minute"; none for a percentage, which its
 * figure carries. */
export function unitOf(r: R): string | null {
  const q = (r.valueQuantity ?? (r.component as { valueQuantity?: unknown }[] | undefined)?.[0]?.valueQuantity) as { unit?: string } | undefined;
  return q?.unit && q.unit !== "%" ? q.unit : null;
}

/** A reading in a chart's cell: its figure alone, "96%", "128/76", "A". */
export function cellWords(r: R): string {
  const q = r.valueQuantity as { value?: number; unit?: string } | undefined;
  if (q && q.value != null) return `${q.value}${q.unit === "%" ? "%" : ""}`;
  const parts = r.component as { valueQuantity?: { value?: number } }[] | undefined;
  if (parts?.length && !q) return parts.map((c) => c.valueQuantity?.value ?? "—").join("/");
  return valueWords(r);
}

/** A value as a reading shows it: "96%", "128/76 mmHg", "Alert", "37.2 C". */
export function valueWords(r: R): string {
  const q = r.valueQuantity as { value?: number; unit?: string } | undefined;
  if (q && q.value != null) return `${q.value}${q.unit === "%" ? "%" : q.unit ? ` ${q.unit}` : ""}`;
  if (typeof r.valueInteger === "number") return String(r.valueInteger);
  if (typeof r.valueString === "string") return r.valueString;
  if (r.valueCodeableConcept) return conceptWords(concept(r.valueCodeableConcept));
  const parts = r.component as { valueQuantity?: { value?: number; unit?: string } }[] | undefined;
  if (parts?.length) {
    const unit = parts[0]?.valueQuantity?.unit;
    return `${parts.map((c) => c.valueQuantity?.value ?? "—").join("/")}${unit ? ` ${unit}` : ""}`;
  }
  return "—";
}

export interface Entry {
  when: string | null;
  what: ReactNode;
  status: string;
  detail: ReactNode;
}

/** The four parts of a resource of any kind the chart shows. */
export function entryOf(r: R): Entry {
  switch (r.resourceType) {
    case "Condition":
      return {
        when: str(r.onsetDateTime) || str(r.recordedDate) || null,
        what: conceptWords(concept(r.code)),
        status: codeWords(concept(r.clinicalStatus)),
        detail: (r.category as Concept[] | undefined)?.map((c) => codeWords(c)).join(", ") ?? "",
      };
    case "Task":
      return {
        when: str(r.authoredOn) || null,
        what: r.code ? conceptWords(concept(r.code)) : str(r.description) || "—",
        status: str(r.status),
        detail: r.code && r.description ? str(r.description) : (r.owner as Ref | undefined)?.reference ? <RefLink reference={(r.owner as Ref).reference} display={(r.owner as Ref).display} /> : "",
      };
    case "Encounter": {
      const period = r.period as { start?: string; end?: string } | undefined;
      const place = (r.location as { location?: Ref }[] | undefined)?.slice(-1)[0]?.location;
      return {
        when: period?.start ?? null,
        what: (r.type as Concept[] | undefined)?.length ? conceptWords(first<Concept>(r.type)) : r.class ? codeWords({ coding: [r.class as { display?: string; code?: string }] }) : "Visit",
        status: str(r.status),
        detail: (
          <>
            {place ? <RefLink reference={place.reference} display={place.display} /> : null}
            {period?.end ? `${place ? " · " : ""}until ${recordTime(period.end)}` : ""}
          </>
        ),
      };
    }
    case "DocumentReference":
      return {
        when: str(r.date) || null,
        what: conceptWords(concept(r.type)),
        status: str(r.status),
        detail: str(r.description) ? `“${str(r.description)}”` : "",
      };
    case "Communication": {
      const said = (r.payload as { contentString?: string }[] | undefined)?.map((p) => p.contentString).filter(Boolean).join(" ");
      return {
        when: str(r.sent) || null,
        what: (r.category as Concept[] | undefined)?.length ? codeWords(first<Concept>(r.category)) : "Message",
        status: str(r.status),
        detail: said ? `“${said}”` : "",
      };
    }
    case "Observation":
      return { when: str(r.effectiveDateTime) || null, what: conceptWords(concept(r.code)), status: str(r.status), detail: valueWords(r) };
    case "DiagnosticReport":
      return { when: str(r.effectiveDateTime) || str(r.issued) || null, what: conceptWords(concept(r.code)), status: str(r.status), detail: str(r.conclusion) };
    case "Procedure": {
      const p = r.performedPeriod as { start?: string } | undefined;
      return { when: str(r.performedDateTime) || p?.start || null, what: conceptWords(concept(r.code)), status: str(r.status), detail: "" };
    }
    case "Appointment":
      return {
        when: str(r.start) || null,
        what: (r.serviceType as Concept[] | undefined)?.length ? conceptWords(first<Concept>(r.serviceType)) : str(r.description) || "—",
        status: str(r.status),
        detail: <RefLink reference={`Appointment/${r.id}`} display="Open" />,
      };
    case "AllergyIntolerance":
      return { when: str(r.recordedDate) || null, what: conceptWords(concept(r.code)), status: str(r.criticality), detail: (r.category as string[] | undefined)?.join(", ") ?? "" };
    case "MedicationRequest":
      return {
        when: str(r.authoredOn) || null,
        what: conceptWords(concept(r.medicationCodeableConcept)),
        status: str(r.status),
        detail: (r.dosageInstruction as { text?: string }[] | undefined)?.[0]?.text ?? "",
      };
    case "Immunization":
      return { when: str(r.occurrenceDateTime) || null, what: conceptWords(concept(r.vaccineCode)), status: str(r.status), detail: "" };
    case "Device":
      return { when: null, what: conceptWords(concept(r.type)), status: str(r.status), detail: str(r.manufacturer) };
    default:
      return { when: null, what: r.resourceType, status: str(r.status), detail: "" };
  }
}

/** A section of a patient's chart: the searches that fill it, and the server sort of each. */
export interface ChartSearch {
  type: string;
  params: Record<string, string>;
  /** The search parameter its "When" sorts by, newest first. */
  sort: string;
}

export interface ChartSection {
  key: string;
  label: string;
  searches: ChartSearch[];
  /** Shown only when the record holds any (the sections the page had before 0.10.1). */
  onlyIfAny?: boolean;
}

export function chartSections(patientId: string): ChartSection[] {
  const p = { patient: `Patient/${patientId}` };
  return [
    { key: "observations", label: "Observations", searches: [{ type: "Observation", params: { ...p, category: BEDSIDE_CATEGORIES }, sort: "date" }] },
    { key: "problems", label: "Problems", searches: [{ type: "Condition", params: p, sort: "onset-date" }] },
    { key: "visits", label: "Visits", searches: [{ type: "Encounter", params: p, sort: "date" }] },
    { key: "tasks", label: "Tasks", searches: [{ type: "Task", params: p, sort: "authored-on" }] },
    {
      key: "notes",
      label: "Notes",
      searches: [
        { type: "DocumentReference", params: p, sort: "date" },
        { type: "Communication", params: p, sort: "sent" },
      ],
    },
    {
      key: "results",
      label: "Results",
      searches: [
        { type: "Observation", params: { ...p, category: "laboratory" }, sort: "date" },
        { type: "DiagnosticReport", params: p, sort: "date" },
      ],
    },
    { key: "procedures", label: "Procedures", searches: [{ type: "Procedure", params: p, sort: "date" }] },
    { key: "appointments", label: "Appointments", searches: [{ type: "Appointment", params: p, sort: "date" }] },
    { key: "allergies", label: "Allergies", onlyIfAny: true, searches: [{ type: "AllergyIntolerance", params: p, sort: "date" }] },
    { key: "medications", label: "Medications", onlyIfAny: true, searches: [{ type: "MedicationRequest", params: p, sort: "authoredon" }] },
    { key: "immunizations", label: "Immunizations", onlyIfAny: true, searches: [{ type: "Immunization", params: p, sort: "date" }] },
    { key: "devices", label: "Devices", onlyIfAny: true, searches: [{ type: "Device", params: p, sort: "_lastUpdated" }] },
  ];
}
