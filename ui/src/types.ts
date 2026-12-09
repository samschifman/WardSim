// SPDX-License-Identifier: Apache-2.0

/** An event on the full-hospital event stream: a CloudEvents 1.0 envelope carrying FHIR. */
export interface CloudEvent {
  specversion: "1.0";
  id: string;
  source: string;
  type:
    | "org.wardsim.record.created"
    | "org.wardsim.record.updated"
    | "org.wardsim.timer.fired";
  subject?: string;
  /** Simulated time. */
  time: string;
  datacontenttype: string;
  /** Wall-clock time. */
  walltime: string;
  runid: string;
  sequence: string;
  traceparent?: string;
  data: Record<string, unknown>;
}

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
  | "appointment.rescheduled"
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
  "appointment.rescheduled",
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
  scenarioId?: string;
  scenarioName?: string;
}

export interface ClockResponse {
  simTime: string;
  factor: number;
  running: boolean;
}

export type CaseOutcome = "saved" | "rescheduled" | "cancelled";

export interface CaseOutcomeRecord {
  appointmentRef: string;
  patientName: string;
  outcome: CaseOutcome;
  delayMinutes: number | null;
  score: number;
}

export interface ORUtilizationRecord {
  locationRef: string;
  locationName: string;
  usedMinutes: number;
  availableMinutes: number;
  utilizationPct: number;
}

export interface MetricsSnapshot {
  firstCaseOnTime: boolean | null;
  cancellations: number;
  utilizationPct: number | null;
  turnoverMinAvg: number | null;
  caseStatus: CaseStatus;
  caseOutcomes: CaseOutcomeRecord[];
  orUtilization: ORUtilizationRecord[];
  runScore: number | null;
}

export interface RunScorecard {
  runId: string;
  scenarioId: string;
  completedAt: string;
  runScore: number;
  finalMetrics: MetricsSnapshot;
}

export interface ScenariosResponse {
  scenarios: string[];
}

export interface EventsResponse {
  events: WardSimEvent[];
}

export interface ScorecardsResponse {
  scorecards: RunScorecard[];
}
