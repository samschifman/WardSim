// SPDX-License-Identifier: Apache-2.0
/** The view index of a run, format 2 (ARCHITECTURE §11; `wardsim_contracts.view_index`). */

/** The one format this viewer reads. An index in another is rebuilt with `wardsim run index`. */
export const VIEW_FORMAT = 2;

export type Entity = Record<string, unknown> & { id: string };
/** kind -> id -> entity */
export type Truth = Record<string, Record<string, Entity>>;
/** "Type/id" -> [hour, seq] of the write that holds the body, and the patient it is about */
export type Pointers = Record<string, [number, number, (string | null)?]>;
export type FhirResource = Record<string, unknown> & { resourceType: string; id: string };

export interface ViewIndex {
  format: number;
  run: string;
  keyEveryHours: number;
  span: { firstSeq: number; lastSeq: number; simStart?: number; simEnd: number };
  /** [hour, first seq, last seq] for each hour with entries */
  hours: [number, number, number][];
  keys: number[];
  units: string[];
  /** A decimal string from format 2 (U21); a number in an older index. */
  seed?: string | number | null;
  start?: string | null;
  live?: boolean | null;
}

export interface ViewKey {
  hour: number;
  /** The last entry before the key (format 2). */
  seq?: number;
  truth: Truth;
  record: Pointers;
}

export interface LogEntry {
  seq: number;
  simTime: number;
  wallTime?: number;
  kind: string;
  actor?: string;
  cause?: number | null;
  visibility?: string;
  payload: Record<string, unknown>;
}

export interface LayoutWords {
  kind: string;
  label: string;
  one: string;
}

export interface Layout {
  board: { unit: string; at: { col: number; row: number; width?: number; height?: number }; places: LayoutWords[] }[];
  acuity?: string | null;
  /** The acuity need's values, most urgent first, as the vocabulary lists them (V1). */
  acuityValues?: string[];
  strips: { label: string; unit: string; form: string; place?: string | null; role?: string | null; point?: string | null }[];
  chart: { section: string; label: string; resources: string[] }[];
  devices: LayoutWords[];
  /** The scores the hospital adds up, and the codes each is written under (0.10.1). */
  scores?: ScoreDefinition[];
  /** Each unit's own calling rule for a score: the totals at which it asks for a review and at
   * which it calls the team (0.10.1). The viewer shades by these and names no number itself. */
  calls?: CallingRule[];
  /** Short names for codes the record writes, for labels (0.10.1): the hospital's own words. */
  codes?: { system?: string | null; code: string; label: string }[];
}

export interface ScoreDefinition {
  score: string;
  label: string | null;
  codes: { system: string | null; code: string | null }[];
}

export interface CallingRule {
  unit: string;
  score: string;
  review: number | null;
  call: number;
}

/** The state at a moment: the truth, and the record as pointers to the writes that hold it. */
export interface State {
  seq: number;
  simTime: number;
  truth: Truth;
  record: Pointers;
}
