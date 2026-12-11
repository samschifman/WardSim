// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";

import { exchangesIn } from "./exchanges";
import type { LogEntry } from "./types";

const message = (seq: number, after: Record<string, unknown>): LogEntry => ({
  seq,
  simTime: seq,
  kind: "truth",
  payload: { entityKind: "message", entityId: "message/q-1/n", after },
});

describe("a conversation", () => {
  it("is the question and its reply together, from the last version of the message", () => {
    const asked = { sender: "agent-7", owner: "u/nurse/day-1", text: "Are you free?", reply: "", sent: 100, answered: null, purpose: "ask_availability" };
    const replied = { ...asked, reply: "I am free.", answered: 160, status: "answered" };
    const [x] = exchangesIn([message(1, asked), message(2, replied)]);
    expect(x).toMatchObject({ sender: "agent-7", owner: "u/nurse/day-1", question: "Are you free?", reply: "I am free.", sent: 100, answered: 160 });
  });
});
