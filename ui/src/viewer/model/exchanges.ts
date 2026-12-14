// SPDX-License-Identifier: Apache-2.0
/** Conversations from a history (H55): the last version of each message, question and reply. */
import type { LogEntry } from "../model/types";

export interface Exchange {
  id: string;
  sender: string;
  owner: string;
  purpose: string;
  question: string;
  reply: string;
  sent: number;
  answered: number | null;
  subject: string;
}

function s(v: unknown): string {
  return typeof v === "string" ? v : "";
}

/** The last version of each message in a history, as exchanges, newest first. */
export function exchangesIn(entries: LogEntry[]): Exchange[] {
  const last = new Map<string, Record<string, unknown>>();
  for (const e of entries) {
    if (e.payload?.entityKind !== "message") continue;
    const after = (e.payload.after ?? e.payload.before) as Record<string, unknown> | undefined;
    if (after) last.set(String(e.payload.entityId), after);
  }
  return [...last.entries()]
    .map(([id, m]) => ({
      id,
      sender: s(m.sender),
      owner: s(m.owner),
      purpose: s(m.purpose),
      question: s(m.text),
      reply: s(m.reply),
      sent: Number(m.sent ?? 0),
      answered: typeof m.answered === "number" ? m.answered : null,
      subject: s((m.about as Record<string, unknown> | undefined)?.subject),
    }))
    .sort((a, b) => b.sent - a.sent);
}

