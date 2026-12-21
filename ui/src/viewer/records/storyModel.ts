// SPDX-License-Identifier: Apache-2.0
/**
 * A patient's story (0.10.1, D2): one timeline of what the record says about them and who wrote
 * it — their score at each set of observations, each note, each Task with the identity that wrote
 * it (from the run's log, which the record does not hold), each attendance — and, under the Truth
 * lens only, the start of each episode. Which Observation is the score comes from the layout's
 * codes, and its shade from the hospital's own rule (decision 436); the lanes' names come from the
 * layout's chart sections. Nothing here names a score, a service or a unit.
 */
import { conceptWords, type Concept } from "../../record/words";
import { ruleFor, scoreOf, shadeOf, type Shade } from "../model/scores";
import type { CallingRule, FhirResource, Layout, LogEntry } from "../model/types";
import { designator } from "../panels/identity";

export type Lane = "note" | "task" | "attendance" | "episode";

export interface StoryScore {
  t: number;
  total: number;
  shade: Shade;
  who: string;
}

export interface StoryMark {
  t: number;
  lane: Lane;
  words: string;
  /** Who wrote it, from the log: a member of staff, an attached system, or the world. */
  who: string;
  seq: number;
}

export interface Story {
  scores: StoryScore[];
  marks: StoryMark[];
  rule: CallingRule | null;
  /** The score's name, from the layout. */
  scoreLabel: string | null;
  /** Each lane's name, from the layout's chart sections where one holds its kind of resource. */
  lanes: Record<Lane, string>;
}

/** Who wrote an entry, as the log has it. */
export function writer(entry: LogEntry): string {
  const actor = entry.actor ?? "";
  if (entry.kind.startsWith("agent")) return actor || "an attached system";
  if (actor.split("/").length >= 3) return designator(actor);
  if (!actor || actor === "world") return "the hospital";
  return actor;
}

function str(v: unknown): string {
  return typeof v === "string" ? v : "";
}

function atOnce(body: FhirResource): boolean {
  const period = body.period as { start?: string; end?: string } | undefined;
  return !!period?.start && period.start === period.end;
}

function laneName(layout: Layout | null, types: string[], fallback: string): string {
  return layout?.chart?.find((c) => c.resources.some((r) => types.includes(r)))?.label ?? fallback;
}

/** The story, from the patient's history (log entries up to the playhead) and the bodies the
 * record writes among them wrote. `unit` picks a unit's own rule where the lens may know it. */
export function storyOf({
  writes,
  history,
  layout,
  lens,
  unit,
}: {
  writes: { entry: LogEntry; body: FhirResource }[];
  history: LogEntry[];
  layout: Layout | null;
  lens: string;
  unit?: string | null;
}): Story {
  const scores: StoryScore[] = [];
  const marks: StoryMark[] = [];
  let scoreName: string | null = null;
  let rule: CallingRule | null = null;
  const firstStatus = new Map<string, string>();
  for (const { entry, body } of writes) {
    const address = str(entry.payload.address);
    const type = body.resourceType;
    if (!firstStatus.has(address)) firstStatus.set(address, str(body.status));
    if (type === "Observation") {
      const def = scoreOf(layout, (body.code as Concept | undefined)?.coding as { system?: string; code?: string }[] | undefined);
      const total = body.valueInteger;
      if (!def || typeof total !== "number") continue;
      scoreName = def.label ?? def.score;
      rule = ruleFor(layout, def.score, lens === "truth" ? unit : null);
      scores.push({ t: entry.simTime, total, shade: shadeOf(total, rule), who: writer(entry) });
    } else if (type === "DocumentReference" || type === "Communication") {
      const said =
        str(body.description) ||
        ((body.payload as { contentString?: string }[] | undefined) ?? []).map((p) => str(p.contentString)).filter(Boolean).join(" ") ||
        conceptWords(body.type as Concept);
      marks.push({ t: entry.simTime, lane: "note", words: said, who: writer(entry), seq: entry.seq });
    } else if (type === "Task") {
      // Each write of a Task: asked for, then taken on, then done — each with who wrote it.
      const what = body.code ? conceptWords(body.code as Concept) : str(body.description) || type;
      marks.push({ t: entry.simTime, lane: "task", words: `${what} · ${str(body.status)}`, who: writer(entry), seq: entry.seq });
    } else if (type === "Encounter" && firstStatus.get(address) === "finished" && (atOnce(body) || writer(entry) !== "the hospital")) {
      // A visit written finished at once, begun and ended together or by someone who came, is an
      // attendance (a review, a team's visit) — not a stay, nor a past visit copied in at the start.
      const kind = (body.type as Concept[] | undefined)?.[0];
      marks.push({ t: entry.simTime, lane: "attendance", words: kind ? conceptWords(kind) : "Attended", who: writer(entry), seq: entry.seq });
    }
  }
  if (lens === "truth") {
    for (const e of history) {
      if (e.payload?.event !== "episode_began") continue;
      marks.push({ t: e.simTime, lane: "episode", words: str(e.payload.episode).replace(/[-_]/g, " ") || "an episode", who: "the world", seq: e.seq });
    }
  }
  marks.sort((a, b) => a.t - b.t || a.seq - b.seq);
  return {
    scores,
    marks,
    rule,
    scoreLabel: scoreName,
    lanes: {
      note: laneName(layout, ["DocumentReference", "Communication"], "Notes"),
      task: laneName(layout, ["Task"], "Tasks"),
      attendance: "Attendances",
      episode: "Episodes (the truth only)",
    },
  };
}
