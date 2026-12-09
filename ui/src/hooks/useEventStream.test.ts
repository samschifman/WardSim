// SPDX-License-Identifier: Apache-2.0
import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { CloudEvent } from "../types";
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

function recordEvent(id: string, type: CloudEvent["type"], resourceType: string): CloudEvent {
  return {
    specversion: "1.0",
    id,
    source: "/wardsim/run-1",
    type,
    subject: `wardsim.event.record.${resourceType}.updated.ed-1`,
    time: "2027-03-01T08:00:00+00:00",
    datacontenttype: "application/fhir+json",
    walltime: "2026-12-09T10:00:00+00:00",
    runid: "run-1",
    sequence: id,
    data: { resourceType, id: "x", status: "arrived" },
  };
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

    const evt1 = recordEvent("1", "org.wardsim.record.created", "Encounter");
    const evt2 = recordEvent("2", "org.wardsim.record.updated", "Encounter");

    act(() => es.emit("org.wardsim.record.created", evt1));
    act(() => es.emit("org.wardsim.record.updated", evt2));

    expect(result.current.events).toHaveLength(2);
    expect(result.current.events[0].id).toBe("2");
    expect(result.current.events[1].id).toBe("1");
  });

  it("clears events", () => {
    const { result } = renderHook(() => useEventStream());
    const es = MockEventSource.instances[0];

    act(() =>
      es.emit(
        "org.wardsim.timer.fired",
        recordEvent("1", "org.wardsim.timer.fired", "Basic"),
      ),
    );
    expect(result.current.events).toHaveLength(1);

    act(() => result.current.clear());
    expect(result.current.events).toHaveLength(0);
  });

  it("ignores event types that are not on the stream any more", () => {
    const { result } = renderHook(() => useEventStream());
    const es = MockEventSource.instances[0];
    act(() => es.emit("command.accepted", { id: "9" }));
    act(() => es.emit("metrics.updated", { id: "10" }));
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
