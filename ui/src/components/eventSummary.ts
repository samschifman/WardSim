// SPDX-License-Identifier: Apache-2.0
import type { EventType, WardSimEvent } from "../types";

type Category = "lifecycle" | "clinical" | "metrics" | "command-result";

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
  "staff.assigned": "clinical",
  "device.unavailable": "clinical",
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
};

export const CATEGORY_COLORS: Record<Category, string> = {
  lifecycle: "blue",
  clinical: "orange",
  metrics: "green",
  "command-result": "violet",
};

export function getCategory(type: EventType): Category {
  return CATEGORY_MAP[type];
}

export function getCategoryColor(type: EventType): string {
  return CATEGORY_COLORS[getCategory(type)];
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
      return `Appointment created: ${p.appointment ?? ""}`;
    case "appointment.updated":
      return `Appointment updated: ${p.appointment ?? ""}`;
    case "appointment.cancelled":
      return `Appointment cancelled: ${p.appointment ?? ""}`;
    case "staff.assigned":
      return `Staff assigned: ${p.practitioner ?? ""}`;
    case "device.unavailable":
      return `Device unavailable: ${p.device ?? ""}`;
    case "supply.delayed":
      return `Supply delayed: ${p.supply ?? ""}`;
    case "instruments.unsterilized":
      return `Instruments unsterilized: ${p.instrument ?? ""}`;
    case "communication.received":
      return `Communication: ${p.subject ?? ""}`;
    case "task.created":
      return `Task created: ${p.task ?? ""}`;
    case "task.closed":
      return `Task closed: ${p.task ?? ""}`;
    case "flag.raised":
      return `Flag raised: ${p.code ?? p.flag ?? ""}`;
    case "flag.cleared":
      return `Flag cleared: ${p.code ?? p.flag ?? ""}`;
    case "metrics.updated":
      return "Metrics updated";
    case "command.accepted":
      return `Command accepted: ${p.commandId ?? ""}`;
    case "command.rejected":
      return `Command rejected: ${p.reason ?? ""}`;
    case "command.applied":
      return `Command applied: ${p.commandId ?? ""}`;
  }
}
