// SPDX-License-Identifier: Apache-2.0
/**
 * A run still being written (H56; VIEWER_DESIGN §7.4). Live is replay at the head: this is a view
 * source like any other, made of the partial index on disk (H47), the state "as of now" from the
 * observer face, and the observer's stream of entries since — kept in memory. The viewer reduces
 * over it as it does over a finished run.
 *
 * Joining: subscribe to the stream first, then ask for the state now, and keep only streamed
 * entries after its sequence number. Moments in the open hour before joining show the state at
 * joining — the entries before it in that hour were not seen.
 */
import type { FhirResource, Layout, LogEntry, Pointers, ViewIndex, ViewKey } from "../model/types";
import { HttpViewSource, type Series, type ViewSource } from "./source";

export interface LiveKey {
  hour: number;
  seq: number;
  simTime: number;
  truth: ViewKey["truth"];
  record: Pointers;
  pending: Record<string, FhirResource>;
  keyEveryHours?: number;
  keys?: number[];
  seed?: number | null;
  start?: string | null;
}

export interface Streamed {
  entry: LogEntry;
  body?: FhirResource;
}

/** What the live source needs from outside: the files on disk, the state now, and the stream. */
export interface LiveFeeds {
  disk: ViewSource;
  now: () => Promise<LiveKey>;
  /** Subscribe; returns a way to stop. */
  subscribe: (onEntry: (message: Streamed) => void) => () => void;
}

const HOUR = 3600;

export class LiveViewSource implements ViewSource {
  readonly run: string;
  private joined: LiveKey | null = null;
  private early: Streamed[] = [];
  private entries: LogEntry[] = [];
  private bodies = new Map<number, Record<string, FhirResource>>();
  private listeners = new Set<() => void>();
  private stop: (() => void) | null = null;
  private diskIndex: ViewIndex | null = null;
  private diskRead = 0;

  constructor(private readonly feeds: LiveFeeds) {
    this.run = feeds.disk.run;
  }

  /** Join the run: subscribe, then take the state now. */
  async start(): Promise<void> {
    this.stop = this.feeds.subscribe((m) => this.take(m));
    const key = await this.feeds.now();
    this.joined = key;
    const hour = key.hour;
    const at = this.bodies.get(hour) ?? {};
    for (const [seq, body] of Object.entries(key.pending)) at[seq] = body;
    this.bodies.set(hour, at);
    this.diskIndex = await this.feeds.disk.index().catch(() => null);
    for (const m of this.early) this.take(m);
    this.early = [];
    this.changed();
  }

  close(): void {
    this.stop?.();
  }

  /** Called whenever the run grows. */
  onChange(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  private changed(): void {
    for (const l of this.listeners) l();
  }

  private take({ entry, body }: Streamed): void {
    if (!this.joined) {
      this.early.push({ entry, body });
      return;
    }
    if (entry.seq <= Math.max(this.joined.seq, this.entries[this.entries.length - 1]?.seq ?? 0)) return;
    this.entries.push(entry);
    if (body) {
      const hour = Math.floor(entry.simTime / HOUR);
      const at = this.bodies.get(hour) ?? {};
      at[String(entry.seq)] = body;
      this.bodies.set(hour, at);
    }
    this.changed();
  }

  /** The last hour the disk has closed, or -1. */
  private closedHour(): number {
    const hours = this.diskIndex?.hours ?? [];
    return hours.length ? hours[hours.length - 1][0] : -1;
  }

  /** Finished: the index on disk is the finished one, and is all there is to read. */
  private finished(): boolean {
    return !!this.diskIndex && !this.diskIndex.live;
  }

  /**
   * The partial index on disk for every hour it has closed — complete, whatever the stream may
   * have dropped — and what has been seen since for the hours still open. Once the run is
   * finished, the finished index alone.
   */
  async index(): Promise<ViewIndex> {
    if (!this.diskIndex || Date.now() - this.diskRead > 2000) {
      this.diskRead = Date.now();
      this.diskIndex = (await this.feeds.disk.index().catch(() => this.diskIndex)) ?? this.diskIndex;
    }
    const joined = this.joined;
    if (!joined) throw new Error("not joined yet");
    if (this.finished() && this.diskIndex) return this.diskIndex;
    // Before the first hour closes there is no index on disk yet: the state now stands in for it.
    const disk: ViewIndex = this.diskIndex ?? {
      format: 1,
      run: this.run,
      keyEveryHours: joined.keyEveryHours ?? 6,
      span: { firstSeq: 1, lastSeq: joined.seq, simEnd: joined.simTime },
      hours: [],
      keys: (joined.keys ?? [0]).filter((k) => k < joined.hour),
      units: [],
      seed: joined.seed ?? null,
      start: joined.start ?? null,
    };
    const closed = this.closedHour();
    const hours = new Map<number, [number, number, number]>();
    for (const h of disk.hours) hours.set(h[0], h);
    if (joined.hour > closed) hours.set(joined.hour, [joined.hour, joined.seq + 1, joined.seq]);
    for (const e of this.entries) {
      const h = Math.floor(e.simTime / HOUR);
      if (h <= closed) continue;
      const row = hours.get(h) ?? [h, e.seq, e.seq];
      row[1] = Math.min(row[1], e.seq);
      row[2] = Math.max(row[2], e.seq);
      hours.set(h, row);
    }
    const keys = new Set(disk.keys.filter((k) => k <= closed + 1));
    if (joined.hour > closed) keys.add(joined.hour);
    const last = this.entries[this.entries.length - 1];
    return {
      ...disk,
      hours: [...hours.values()].sort((a, b) => a[0] - b[0]),
      keys: [...keys].sort((a, b) => a - b),
      span: {
        firstSeq: disk.span.firstSeq,
        lastSeq: Math.max(last?.seq ?? 0, joined.seq, disk.span.lastSeq),
        simEnd: Math.max(last?.simTime ?? 0, joined.simTime, disk.span.simEnd),
      },
      live: true,
    };
  }

  /** The hours read from what was seen since joining, rather than from the disk. */
  private fromMemory(hour: number): boolean {
    return !!this.joined && !this.finished() && hour > this.closedHour();
  }

  async key(hour: number): Promise<ViewKey> {
    if (this.joined && hour === this.joined.hour && this.fromMemory(hour)) {
      return { hour, truth: this.joined.truth, record: this.joined.record };
    }
    return this.feeds.disk.key(hour);
  }

  async chunk(hour: number): Promise<LogEntry[]> {
    if (this.fromMemory(hour)) return this.entries.filter((e) => Math.floor(e.simTime / HOUR) === hour);
    return this.feeds.disk.chunk(hour);
  }

  async record(hour: number): Promise<Record<string, FhirResource>> {
    const memory = this.bodies.get(hour);
    if (this.fromMemory(hour)) return { ...(memory ?? {}) };
    const disk = await this.feeds.disk.record(hour);
    // A record write's body for the hour joined in may have come with the state now.
    return memory ? { ...memory, ...disk } : disk;
  }

  layout(): Promise<Layout | null> {
    return this.feeds.disk.layout();
  }
  lookup(name: string, shard: string): Promise<Record<string, number[]>> {
    return this.feeds.disk.lookup(name, shard);
  }
  series(): Promise<Series | null> {
    return this.feeds.disk.series();
  }
  measures(): Promise<Record<string, unknown> | null> {
    return this.feeds.disk.measures();
  }
  disruptions(): Promise<LogEntry[]> {
    return this.feeds.disk.disruptions();
  }
}

/** The live feeds over the API: the run's files, `/api/observer/live` and `/api/observer/stream`. */
export function apiFeeds(run: string, base = "/api/observer"): LiveFeeds {
  return {
    disk: new HttpViewSource(run, base),
    now: async () => {
      const res = await fetch(`${base}/live`);
      if (!res.ok) throw new Error(`${res.status} asking for the run now`);
      const body = (await res.json()) as { key: LiveKey };
      return body.key;
    },
    subscribe: (onEntry) => {
      const stream = new EventSource(`${base}/stream`);
      const handle = (event: MessageEvent) => {
        try {
          const data = JSON.parse(String(event.data)) as Streamed & { runId?: string };
          if (!data.runId || data.runId === run) onEntry({ entry: data.entry, body: data.body });
        } catch {
          // a line that is not an entry
        }
      };
      stream.addEventListener("entry", handle as EventListener);
      return () => stream.close();
    },
  };
}
