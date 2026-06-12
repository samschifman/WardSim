// SPDX-License-Identifier: Apache-2.0
import type { EventType, WardSimEvent } from "../types";

type Category = "lifecycle" | "clinical" | "metrics" | "command-result" | "error";

const CATEGORY_MAP: Record<EventType, Category> = {
  "sim.started": "lifecycle",
  "sim.paused": "lifecycle",
  "sim.resumed": "lifecycle",
  "sim.stepped": "lifecycle",
  "sim.completed": "lifecycle",
  "sim.reset": "lifecycle",
  "appointment.created": "clinical",
  "appointment.updated": "clinical",
  "appointment.cancelled": "clinical",
  "appointment.rescheduled": "clinical",
  "encounter.updated": "clinical",
  "staff.assigned": "clinical",
  "device.unavailable": "clinical",
  "device.available": "clinical",
  "supply.delayed": "clinical",
  "instruments.unsterilized": "clinical",
  "communication.received": "clinical",
  "task.created": "clinical",
  "task.closed": "clinical",
  "flag.raised": "clinical",
  "flag.cleared": "clinical",
  "metrics.updated": "metrics",
  "command.accepted": "command-result",
  "command.rejected": "command-result",
  "command.applied": "command-result",
  "error.occurred": "error",
};

export const CATEGORY_COLORS: Record<Category, string> = {
  lifecycle: "blue",
  clinical: "orange",
  metrics: "green",
  "command-result": "violet",
  error: "red",
};

export function getCategory(type: EventType): Category {
  return CATEGORY_MAP[type];
}

export function getCategoryColor(type: EventType): string {
  return CATEGORY_COLORS[getCategory(type)];
}

const FLAG_LABELS: Record<string, string> = {
  rep_delayed: "Vendor Representative Delayed",
  "instruments-unavailable": "Instruments Unavailable",
  "or-conflict": "OR Scheduling Conflict",
  equipment_malfunction: "Equipment Malfunction",
  staff_shortage: "Staff Shortage",
};

function humanizeFlag(val: unknown): string {
  const code = extractCode(val);
  return FLAG_LABELS[code] ?? humanizeId(code);
}

function humanizeId(id: string): string {
  if (!id) return "";
  return id
    .replace(/[-_]/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

function extractDisplay(val: unknown): string {
  if (typeof val === "string") {
    if (val.includes("/")) {
      const parts = val.split("/");
      return humanizeId(parts[parts.length - 1]);
    }
    return val;
  }
  if (val && typeof val === "object") {
    const obj = val as Record<string, unknown>;
    if (typeof obj.display === "string") return obj.display;
    if (typeof obj.reference === "string") return extractDisplay(obj.reference);
  }
  return "";
}

function extractCode(val: unknown): string {
  if (typeof val === "string") return val;
  if (val && typeof val === "object") {
    const obj = val as Record<string, unknown>;
    if (typeof obj.text === "string") return obj.text;
    const coding = obj.coding;
    if (Array.isArray(coding) && coding.length > 0) {
      const first = coding[0] as Record<string, unknown>;
      if (typeof first.display === "string") return first.display;
      if (typeof first.code === "string") return first.code;
    }
  }
  return "";
}

export function summarize(event: WardSimEvent): string {
  const p = event.payload;
  switch (event.type) {
    case "sim.started":
      return "Simulation started";
    case "sim.paused":
      return "Simulation paused";
    case "sim.resumed":
      return "Simulation resumed";
    case "sim.stepped":
      return "Simulation stepped";
    case "sim.completed":
      return "Simulation completed";
    case "sim.reset":
      return "Simulation reset";
    case "appointment.created":
      return `Appointment created: ${extractDisplay(p.appointment)}`;
    case "appointment.updated":
      return `Appointment updated: ${extractDisplay(p.appointment)}`;
    case "appointment.cancelled":
      return `Appointment cancelled: ${extractDisplay(p.appointment)}`;
    case "appointment.rescheduled":
      return `Appointment rescheduled: ${extractDisplay(p.original)} → ${extractDisplay(p.newAppointment)}${typeof p.newStart === "string" ? ` at ${p.newStart}` : ""}`;
    case "encounter.updated":
      return `Encounter updated: ${extractDisplay(p.subject ?? p.id)}`;
    case "staff.assigned":
      return `Staff assigned: ${extractDisplay(p.practitioner)}`;
    case "device.unavailable":
      return `Device unavailable: ${extractDisplay(p.device)}`;
    case "device.available":
      return `Device available: ${extractDisplay(p.device)}`;
    case "supply.delayed":
      return `Supply delayed: ${extractDisplay(p.supply)}`;
    case "instruments.unsterilized":
      return `Instruments unsterilized: ${extractDisplay(p.instrument)}`;
    case "communication.received":
      return `Communication: ${extractDisplay(p.subject)}`;
    case "task.created":
      return `Task created: ${extractDisplay(p.task)}`;
    case "task.closed":
      return `Task closed: ${extractDisplay(p.task)}`;
    case "flag.raised":
      return `Flag raised: ${humanizeFlag(p.code ?? p.flag)}`;
    case "flag.cleared":
      return `Flag cleared: ${humanizeFlag(p.code ?? p.flag)}`;
    case "metrics.updated":
      return "Metrics updated";
    case "command.accepted":
      return `Command accepted: ${p.commandId ?? ""}`;
    case "command.rejected":
      return `Command rejected: ${p.reason ?? ""}`;
    case "command.applied":
      return `Command applied: ${p.commandId ?? ""}`;
    case "error.occurred":
      return `Error: ${p.message ?? "unknown error"}${p.source ? ` (${p.source})` : ""}`;
  }
}
