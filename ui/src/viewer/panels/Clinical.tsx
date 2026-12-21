// SPDX-License-Identifier: Apache-2.0
/**
 * A patient's clinical state in their panel (0.10.1, 31.2): their latest readings and score —
 * shaded by their ward's own rule, the figure always shown — the episodes they are in (Truth lens
 * only: the record does not hold them), and the calls, reviews and concerns about them, up to the
 * playhead. Everything comes from the run: the readings' names and the events' as the engine
 * logged them, the rule from the layout. Nothing here names a score, a unit or a service.
 */
import type { CallingRule, Entity, Layout, LogEntry } from "../model/types";
import { shadeOf } from "../model/scores";
import { age } from "../board/format";
import { formatClock } from "../timeline/clock";

/** What the engine logs about calls for help, and how the panel says each. */
const CALL_EVENTS: Record<string, string> = {
  trigger: "reached the calling total",
  call_made: "the team called",
  call_not_made: "the team not called",
  review_asked: "a review asked for",
  review_not_asked: "a review not asked for",
  review_made: "reviewed",
  review_not_made: "the review not made",
  concern: "a nurse's concern",
};

/** The words for one such event. A trigger is logged both when the score reached the calling
 * total (`why: number`) and when a worry short of it was acted on (`why: worry`): each says which. */
function callWords(payload: Record<string, unknown>): string {
  if (payload.event === "trigger" && payload.why === "worry") return "a worry short of the calling total";
  return CALL_EVENTS[String(payload.event)] ?? String(payload.event);
}

function num(v: unknown): number | null {
  return typeof v === "number" && Number.isFinite(v) ? v : null;
}

export function PatientClinical({ patient, history, layout, t, start, lens }: {
  patient: Entity | undefined;
  history: LogEntry[];
  layout: Layout | null;
  t: number;
  start: string | null | undefined;
  lens: string;
}) {
  const clinical = (patient?.clinical ?? {}) as {
    last?: { at?: number; score?: number };
    episodes?: { kind?: string; onset?: number }[];
    calling?: unknown;
    reviewing?: unknown;
    attended?: { at?: number; score?: number };
  };
  const measured = history.filter((e) => e.payload?.event === "measured");
  const latest = measured[measured.length - 1];
  const readings = (latest?.payload?.readings ?? {}) as Record<string, unknown>;
  const rule: CallingRule | null = layout?.calls?.find((c) => c.unit === patient?.unit) ?? null;
  const total = num(latest?.payload?.score) ?? num(clinical.last?.score);
  const when = latest?.simTime ?? num(clinical.last?.at);
  const calls = history.filter((e) => typeof e.payload?.event === "string" && e.payload.event in CALL_EVENTS);
  const episodes = lens === "truth" ? clinical.episodes ?? [] : [];
  if (total == null && !Object.keys(readings).length && !calls.length && !episodes.length && !clinical.attended) return null;
  const shade = shadeOf(total, rule);
  return (
    <section aria-label="Clinical state">
      <h5>How they are{lens === "truth" ? "" : " (as the world has it)"}</h5>
      <dl className="viewer-facts">
        {total != null ? (
          <div>
            <dt>Latest score</dt>
            <dd>
              <span className={shade ?? undefined}>&nbsp;<b>{total}</b>&nbsp;</span>
              {when != null ? <span className="viewer-muted"> · {age(Math.max(0, t - when))} ago</span> : null}
              {shade === "score-call" ? " · at or past their ward's calling total" : shade === "score-review" ? " · at or past their ward's review total" : ""}
            </dd>
          </div>
        ) : null}
        {Object.entries(readings).map(([name, value]) => (
          <div key={name}>
            <dt>{name}</dt>
            <dd>{String(value)}</dd>
          </div>
        ))}
        {clinical.calling ? (
          <div><dt>Now</dt><dd>the team is called and on its way</dd></div>
        ) : clinical.reviewing ? (
          <div><dt>Now</dt><dd>a review is asked for</dd></div>
        ) : null}
        {clinical.attended?.at != null ? (
          <div><dt>Last attended</dt><dd>{age(Math.max(0, t - clinical.attended.at))} ago, at a score of {clinical.attended.score ?? "—"}</dd></div>
        ) : null}
      </dl>
      {episodes.length ? (
        <>
          <h5>Episodes (the truth only)</h5>
          <ul className="viewer-activity">
            {episodes.map((e, i) => (
              <li key={i}>{e.kind}{e.onset != null ? `, since ${formatClock(start, e.onset)}` : ""}</li>
            ))}
          </ul>
        </>
      ) : null}
      {calls.length ? (
        <>
          <h5>Calls, reviews and concerns</h5>
          <ul className="viewer-activity">
            {calls.slice(-8).reverse().map((e) => (
              <li key={e.seq}>
                <span className="viewer-time">{formatClock(start, e.simTime).split(" ").slice(-2).join(" ")}</span> {callWords(e.payload)}
                {num(e.payload.score) != null ? ` at ${e.payload.score}` : ""}
              </li>
            ))}
          </ul>
        </>
      ) : null}
    </section>
  );
}
