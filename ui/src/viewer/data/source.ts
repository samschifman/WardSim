// SPDX-License-Identifier: Apache-2.0
/** Where a run's view index comes from: the API's playback endpoints, or memory (tests). */
import type { Layout, LogEntry, ViewIndex, ViewKey, FhirResource } from "../model/types";

export interface ViewSource {
  readonly run: string;
  index(): Promise<ViewIndex>;
  key(hour: number): Promise<ViewKey>;
  /** The entries of one simulated hour; none if the hour had none. */
  chunk(hour: number): Promise<LogEntry[]>;
  /** The bodies of the record writes made in one hour, by seq. */
  record(hour: number): Promise<Record<string, FhirResource>>;
  layout(): Promise<Layout | null>;
  /** A lookup shard: id -> the hours with an entry about it (subjects, people, devices, units). */
  lookup(name: string, shard: string): Promise<Record<string, number[]>>;
  /** Places held by unit and kind, every `step` seconds. */
  series(): Promise<Series | null>;
  /** The run's measures as the engine wrote them; none for a run still being written. */
  measures(): Promise<Record<string, unknown> | null>;
  /** Every disruption entry of the run. */
  disruptions(): Promise<LogEntry[]>;
}

export interface Series {
  step: number;
  held: Record<string, Record<string, number[]>>;
  /** Places whose record says other than the truth, each step (H53). */
  behind?: number[];
  /** The layout's overview strips with their values, each step (H54). */
  strips?: { label: string; unit: string; form: string; values: number[] }[];
  /** Log entries, agents' writes and people coming on or off shift, in each step (H54). */
  activity?: number[];
  agents?: number[];
  shifts?: number[];
}

/** Files under `view/`, fetched once each and kept. */
export class HttpViewSource implements ViewSource {
  private cache = new Map<string, Promise<unknown>>();

  /** How many files are kept in memory at most (U9). */
  static readonly KEEP = 600;

  constructor(
    readonly run: string,
    private readonly base = "/api/observer",
    private readonly token?: string,
  ) {}

  private get<T>(path: string, missing?: T): Promise<T> {
    const known = this.cache.get(path);
    if (known) {
      this.cache.delete(path); // most recently used last
      this.cache.set(path, known);
      return known as Promise<T>;
    }
    const url = `${this.base}/runs/${encodeURIComponent(this.run)}/view/${path}`;
    const headers: Record<string, string> = this.token ? { Authorization: `Bearer ${this.token}` } : {};
    const made = fetch(url, { headers }).then(async (res) => {
      if (res.status === 404 && missing !== undefined) {
        // Not there yet — a run still being written makes it later: not kept (U5).
        this.cache.delete(path);
        return missing;
      }
      if (!res.ok) throw new Error(`${res.status} fetching ${path}`);
      return (await res.json()) as T;
    });
    // A failure is not kept either, so it is asked for again (U5).
    made.catch(() => this.cache.delete(path));
    // The index of a run still being written changes; a file once written does not.
    if (path !== "index.json") {
      this.cache.set(path, made);
      // Kept within a bound, the least recently used let go first (U9).
      while (this.cache.size > HttpViewSource.KEEP) this.cache.delete(this.cache.keys().next().value as string);
    }
    return made;
  }

  index(): Promise<ViewIndex> {
    return this.get<ViewIndex>("index.json");
  }
  key(hour: number): Promise<ViewKey> {
    return this.get<ViewKey>(`keys/${hour}.json`);
  }
  chunk(hour: number): Promise<LogEntry[]> {
    return this.get<LogEntry[]>(`chunks/${hour}.json`, []);
  }
  record(hour: number): Promise<Record<string, FhirResource>> {
    return this.get<Record<string, FhirResource>>(`record/${hour}.json`, {});
  }
  layout(): Promise<Layout | null> {
    return this.get<Layout | null>("layout.json", null);
  }
  lookup(name: string, shard: string): Promise<Record<string, number[]>> {
    return this.get<Record<string, number[]>>(`${name}/${shard}.json`, {});
  }
  series(): Promise<Series | null> {
    return this.get<Series | null>("series.json", null);
  }
  measures(): Promise<Record<string, unknown> | null> {
    return this.get<Record<string, unknown> | null>("measures.json", null);
  }
  disruptions(): Promise<LogEntry[]> {
    return this.get<LogEntry[]>("disruptions.json", []);
  }
}

/** A view index held in memory: tests, and a bundle opened from files. */
export class MemoryViewSource implements ViewSource {
  constructor(
    readonly run: string,
    private readonly files: Record<string, unknown>,
  ) {}

  private file<T>(path: string, missing?: T): Promise<T> {
    if (path in this.files) return Promise.resolve(this.files[path] as T);
    if (missing !== undefined) return Promise.resolve(missing);
    return Promise.reject(new Error(`no ${path}`));
  }

  index(): Promise<ViewIndex> {
    return this.file<ViewIndex>("index.json");
  }
  key(hour: number): Promise<ViewKey> {
    return this.file<ViewKey>(`keys/${hour}.json`);
  }
  chunk(hour: number): Promise<LogEntry[]> {
    return this.file<LogEntry[]>(`chunks/${hour}.json`, []);
  }
  record(hour: number): Promise<Record<string, FhirResource>> {
    return this.file<Record<string, FhirResource>>(`record/${hour}.json`, {});
  }
  layout(): Promise<Layout | null> {
    return this.file<Layout | null>("layout.json", null);
  }
  lookup(name: string, shard: string): Promise<Record<string, number[]>> {
    return this.file<Record<string, number[]>>(`${name}/${shard}.json`, {});
  }
  series(): Promise<Series | null> {
    return this.file<Series | null>("series.json", null);
  }
  measures(): Promise<Record<string, unknown> | null> {
    return this.file<Record<string, unknown> | null>("measures.json", null);
  }
  disruptions(): Promise<LogEntry[]> {
    return this.file<LogEntry[]>("disruptions.json", []);
  }
}
