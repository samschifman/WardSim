// SPDX-License-Identifier: Apache-2.0
import type { CloudEvent, CloudEventType } from "../types";

const COLORS: Record<CloudEventType, string> = {
  "org.wardsim.record.created": "green",
  "org.wardsim.record.updated": "blue",
  "org.wardsim.timer.fired": "violet",
};

const LABELS: Record<CloudEventType, string> = {
  "org.wardsim.record.created": "created",
  "org.wardsim.record.updated": "updated",
  "org.wardsim.timer.fired": "timer",
};

export function getColor(type: CloudEventType): string {
  return COLORS[type] ?? "gray";
}

export function getLabel(type: CloudEventType): string {
  return LABELS[type] ?? type;
}

function text(value: unknown): string | null {
  return typeof value === "string" && value ? value : null;
}

/**
 * One line saying what an event is. It names the FHIR resource and its status, and nothing
 * about any particular kind of unit: the page knows FHIR, not a hospital.
 */
export function summarize(event: CloudEvent): string {
  if (event.type === "org.wardsim.timer.fired") {
    return `Timer fired: ${text(event.data.topic) ?? event.subject ?? "timer"}`;
  }
  const kind = text(event.data.resourceType);
  const id = text(event.data.id);
  if (!kind) return event.subject ?? event.type;
  const status = text(event.data.status);
  const verb = event.type === "org.wardsim.record.created" ? "created" : "updated";
  return `${kind}${id ? `/${id}` : ""} ${verb}${status ? ` — ${status}` : ""}`;
}
