// SPDX-License-Identifier: Apache-2.0

export type RunState =
  | "IDLE"
  | "SEEDING"
  | "RUNNING"
  | "PAUSED"
  | "COMPLETED"
  | "STOPPED";

export type CaseStatus =
  | "on_track"
  | "at_risk"
  | "delayed"
  | "saved"
  | "cancelled";

export type EventType =
  | "sim.started"
  | "sim.paused"
  | "sim.resumed"
  | "sim.stepped"
  | "sim.completed"
  | "sim.reset"
  | "appointment.created"
  | "appointment.updated"
  | "appointment.cancelled"
  | "encounter.updated"
  | "staff.assigned"
  | "device.unavailable"
  | "device.available"
  | "supply.delayed"
  | "instruments.unsterilized"
  | "communication.received"
  | "task.created"
  | "task.closed"
  | "flag.raised"
  | "flag.cleared"
  | "metrics.updated"
  | "command.accepted"
  | "command.rejected"
  | "command.applied"
  | "error.occurred";

export const EVENT_TYPES: EventType[] = [
  "sim.started",
  "sim.paused",
  "sim.resumed",
  "sim.stepped",
  "sim.completed",
  "sim.reset",
  "appointment.created",
  "appointment.updated",
  "appointment.cancelled",
  "encounter.updated",
  "staff.assigned",
  "device.unavailable",
  "device.available",
  "supply.delayed",
  "instruments.unsterilized",
  "communication.received",
  "task.created",
  "task.closed",
  "flag.raised",
  "flag.cleared",
  "metrics.updated",
  "command.accepted",
  "command.rejected",
  "command.applied",
  "error.occurred",
];

export interface CausedBy {
  kind: "command" | "timeline";
  commandId?: string;
  event?: string;
}

export interface WardSimEvent {
  id: string;
  type: EventType;
  simTime: string;
  wallTime: string;
  payload: Record<string, unknown>;
  causedBy?: CausedBy;
}

export interface SimStateResponse {
  state: RunState;
  runId?: string;
}

export interface ClockResponse {
  simTime: string;
  factor: number;
  running: boolean;
}

export interface MetricsSnapshot {
  firstCaseOnTime: boolean | null;
  cancellations: number;
  utilizationPct: number | null;
  turnoverMinAvg: number | null;
  caseStatus: CaseStatus;
}

export interface ScenariosResponse {
  scenarios: string[];
}

export interface EventsResponse {
  events: WardSimEvent[];
}
