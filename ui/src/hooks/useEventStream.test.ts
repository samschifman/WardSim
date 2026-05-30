// SPDX-License-Identifier: Apache-2.0
import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { WardSimEvent } from "../types";
import { useEventStream } from "./useEventStream";

class MockEventSource {
  static instances: MockEventSource[] = [];
  url: string;
  listeners: Record<string, ((e: MessageEvent) => void)[]> = {};
  onopen: (() => void) | null = null;
  onerror: (() => void) | null = null;
  closed = false;

  constructor(url: string) {
    this.url = url;
    MockEventSource.instances.push(this);
    setTimeout(() => this.onopen?.(), 0);
  }

  addEventListener(type: string, handler: (e: MessageEvent) => void) {
    this.listeners[type] = this.listeners[type] || [];
    this.listeners[type].push(handler);
  }

  emit(type: string, data: unknown) {
    for (const h of this.listeners[type] || []) {
      h(new MessageEvent(type, { data: JSON.stringify(data) }));
    }
  }

  close() {
    this.closed = true;
  }
}

describe("useEventStream", () => {
  beforeEach(() => {
    MockEventSource.instances = [];
    vi.stubGlobal("EventSource", MockEventSource);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("connects to the stream URL", () => {
    renderHook(() => useEventStream("/api/stream"));
    expect(MockEventSource.instances).toHaveLength(1);
    expect(MockEventSource.instances[0].url).toBe("/api/stream");
  });

  it("sets connected on open", async () => {
    const { result } = renderHook(() => useEventStream());
    await act(async () => {
      await new Promise((r) => setTimeout(r, 10));
    });
    expect(result.current.connected).toBe(true);
  });

  it("accumulates events newest-first", () => {
    const { result } = renderHook(() => useEventStream());
    const es = MockEventSource.instances[0];

    const evt1: WardSimEvent = {
      id: "1",
      type: "sim.started",
      simTime: "2026-01-01T08:00:00Z",
      wallTime: "2026-05-29T10:00:00Z",
      payload: {},
    };
    const evt2: WardSimEvent = {
      id: "2",
      type: "flag.raised",
      simTime: "2026-01-01T08:05:00Z",
      wallTime: "2026-05-29T10:00:05Z",
      payload: { flag: "rep_delayed" },
    };

    act(() => es.emit("sim.started", evt1));
    act(() => es.emit("flag.raised", evt2));

    expect(result.current.events).toHaveLength(2);
    expect(result.current.events[0].id).toBe("2");
    expect(result.current.events[1].id).toBe("1");
  });

  it("clears events", () => {
    const { result } = renderHook(() => useEventStream());
    const es = MockEventSource.instances[0];

    act(() =>
      es.emit("sim.started", {
        id: "1",
        type: "sim.started",
        simTime: "2026-01-01T08:00:00Z",
        wallTime: "2026-05-29T10:00:00Z",
        payload: {},
      }),
    );
    expect(result.current.events).toHaveLength(1);

    act(() => result.current.clear());
    expect(result.current.events).toHaveLength(0);
  });

  it("closes EventSource on unmount", () => {
    const { unmount } = renderHook(() => useEventStream());
    const es = MockEventSource.instances[0];
    expect(es.closed).toBe(false);
    unmount();
    expect(es.closed).toBe(true);
  });
});
