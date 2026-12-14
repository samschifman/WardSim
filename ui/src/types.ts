// SPDX-License-Identifier: Apache-2.0

/** An event on the event stream: a CloudEvents 1.0 envelope carrying FHIR. */
export interface CloudEvent {
  specversion: "1.0";
  id: string;
  source: string;
  type: CloudEventType;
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

export type CloudEventType =
  | "org.wardsim.record.created"
  | "org.wardsim.record.updated"
  | "org.wardsim.timer.fired";

export const CLOUD_EVENT_TYPES: CloudEventType[] = [
  "org.wardsim.record.created",
  "org.wardsim.record.updated",
  "org.wardsim.timer.fired",
];

export type RunState =
  | "IDLE"
  | "SEEDING"
  | "RUNNING"
  | "PAUSED"
  | "COMPLETED"
  | "STOPPED";

export interface SimStateResponse {
  state: RunState;
  runId?: string | null;
}

export interface ClockResponse {
  simTime: string;
  factor: number;
  running: boolean;
}

/** A run manifest a run can be created from: one of each content package, a length, a start. */
export interface RunManifestSummary {
  run: string;
  description: string;
  /** Configurations the manifest can run on (part 3, H64). */
  configurations?: string[];
}

export interface ManifestsResponse {
  manifests: RunManifestSummary[];
}
