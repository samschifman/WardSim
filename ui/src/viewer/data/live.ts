// SPDX-License-Identifier: Apache-2.0
/**
 * A run still being written (H56; VIEWER_DESIGN §7.4). Live is replay at the head: this is a view
 * source like any other, made of the partial index on disk (H47) and the observer's stream of
 * entries since — kept in memory. The viewer reduces over it as it does over a finished run.
 *
 * Joining (A1, A7): read the partial index the engine keeps on disk from the run's first moment,
 * then follow the stream from the last entry it holds. The API sends what the disk has of the hour
 * still open first, then live entries, filling anything the bus drops; a reconnect resumes from
 * the last entry seen. Nothing the size of the hospital crosses the bus.
 */
import type { FhirResource, Layout, LogEntry, ViewIndex, ViewKey } from "../model/types";
import { VIEW_FORMAT } from "../model/types";
import { HttpViewSource, type Series, type ViewSource } from "./source";

export interface Streamed {
  entry: LogEntry;
  body?: FhirResource;
}

/** What the live source needs from outside: the files on disk, and the stream from a seq. */
export interface LiveFeeds {
  disk: ViewSource;
  /** Follow the run from the entry after `after`; returns a way to stop. */
  subscribe: (after: number, onEntry: (message: Streamed) => void) => () => void;
}

const HOUR = 3600;

export class LiveViewSource implements ViewSource {
  readonly run: string;
  private joined: ViewIndex | null = null;
  private entries: LogEntry[] = [];
  private bodies = new Map<number, Record<string, FhirResource>>();
  private listeners = new Set<() => void>();
  private stop: (() => void) | null = null;
  private diskIndex: ViewIndex | null = null;
  private diskRead = 0;

  constructor(private readonly feeds: LiveFeeds) {
    this.run = feeds.disk.run;
  }

  private closed = false;

  /** Join the run: the partial index on disk, then the stream from where it stops. */
  async start(): Promise<void> {
    const index = await this.feeds.disk.index();
    if (index.format !== VIEW_FORMAT) throw new Error(`view index format ${index.format}`);
    // Closed while the index was being read: it never subscribes (R1-14).
    if (this.closed) return;
    this.joined = index;
    this.diskIndex = index;
    this.diskRead = Date.now();
    this.stop = this.feeds.subscribe(index.span.lastSeq, (m) => this.take(m));
    this.changed();
  }

  close(): void {
    this.closed = true;
    this.stop?.();
    this.stop = null;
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
    if (!this.joined) return;
    const last = this.entries[this.entries.length - 1]?.seq ?? this.joined.span.lastSeq;
    if (entry.seq <= last) return;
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
    const disk = this.diskIndex;
    if (!this.joined || !disk) throw new Error("not joined yet");
    if (this.finished()) {
      this.entries = [];
      this.bodies.clear();
      return disk;
    }
    const closed = this.closedHour();
    // What the disk now holds is let go here: memory stays the size of the hour open (U9).
    if (this.entries.length && Math.floor(this.entries[0].simTime / HOUR) <= closed) {
      this.entries = this.entries.filter((e) => Math.floor(e.simTime / HOUR) > closed);
      for (const hour of [...this.bodies.keys()]) if (hour <= closed) this.bodies.delete(hour);
    }
    const hours = new Map<number, [number, number, number]>();
    for (const h of disk.hours) hours.set(h[0], h);
    for (const e of this.entries) {
      const h = Math.floor(e.simTime / HOUR);
      if (h <= closed) continue;
      const row = hours.get(h) ?? [h, e.seq, e.seq];
      row[1] = Math.min(row[1], e.seq);
      row[2] = Math.max(row[2], e.seq);
      hours.set(h, row);
    }
    const last = this.entries[this.entries.length - 1];
    return {
      ...disk,
      hours: [...hours.values()].sort((a, b) => a[0] - b[0]),
      span: {
        ...disk.span,
        lastSeq: Math.max(last?.seq ?? 0, disk.span.lastSeq),
        simEnd: Math.max(last?.simTime ?? 0, disk.span.simEnd),
      },
      live: true,
    };
  }

  /** The hours read from what was seen since joining, rather than from the disk. */
  private fromMemory(hour: number): boolean {
    return !!this.joined && !this.finished() && hour > this.closedHour();
  }

  async key(hour: number): Promise<ViewKey> {
    return this.feeds.disk.key(hour);
  }

  async chunk(hour: number): Promise<LogEntry[]> {
    if (this.fromMemory(hour)) return this.entries.filter((e) => Math.floor(e.simTime / HOUR) === hour);
    return this.feeds.disk.chunk(hour);
  }

  async record(hour: number): Promise<Record<string, FhirResource>> {
    if (this.fromMemory(hour)) return { ...(this.bodies.get(hour) ?? {}) };
    return this.feeds.disk.record(hour);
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

/** The live feeds over the API: the run's files and `/api/observer/stream`. */
export function apiFeeds(run: string, base = "/api/observer"): LiveFeeds {
  return {
    disk: new HttpViewSource(run, base),
    subscribe: (after, onEntry) => {
      // A browser reconnects by itself and says where it got to (Last-Event-ID): the API resumes.
      const stream = new EventSource(`${base}/stream?run=${encodeURIComponent(run)}&after=${after}`);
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
