// SPDX-License-Identifier: Apache-2.0
/**
 * What part 2.5 adds to a patient's and a person's panel (M13), read from the world's entities
 * and the log, and naming none of what content calls things: who is responsible apart from where
 * the patient lies; why a waiting step waits; open loops and how long they have been open; dues
 * dropped; things held past their need; under the Truth lens, who knows what and the patient's
 * true course beside what was observed; and a person's message load.
 */
import type { Entity, LogEntry, State } from "../model/types";
import { age } from "../board/format";
import { designator } from "./identity";
import { Link } from "./Panels";
import { trueLevel } from "./conditionsModel";

function str(v: unknown): string {
  return typeof v === "string" ? v : v == null ? "" : String(v);
}

export function PatientConditions({
  id,
  patient,
  state,
  history,
  t,
  lens,
}: {
  id: string;
  patient: Entity | undefined;
  state: State;
  history: LogEntry[];
  t: number;
  lens: string;
}) {
  const team = str(patient?.team);
  const member = str(patient?.team_member);
  const outside = str(patient?.outside);
  const open = Object.values(state.truth.intention ?? {}).filter((i) => i.subject === id && i.status === "open");
  const cases = Object.values(state.truth.case ?? {}).filter((c) => c.subject === id && c.status === "active");
  const caseIds = new Set(cases.map((c) => c.id));
  const kept = [...Object.values(state.truth.equipment ?? {}), ...Object.values(state.truth.place ?? {})].filter(
    (thing) => typeof thing.need_ended === "number" && caseIds.has(str(thing.owner)),
  );
  const lapsed = history.filter((e) => e.payload?.event === "due_lapsed");
  const knowers: Record<string, string[]> = {};
  if (lens === "truth") {
    for (const person of Object.values(state.truth.person ?? {})) {
      for (const k of (person.knows as string[] | undefined) ?? []) {
        const [subject, fact] = k.split("|");
        if (subject === id) (knowers[fact] ??= []).push(person.id);
      }
    }
  }
  const facts = (patient?.facts ?? {}) as Record<string, { true?: number; recorded?: number }>;
  const observed = history.filter((e) => e.payload?.event === "observed").slice(-3);
  const level = lens === "truth" ? trueLevel(patient?.course as Record<string, number> | undefined, t) : null;
  if (!team && !outside && !open.length && !kept.length && !lapsed.length && !Object.keys(facts).length && !observed.length && level === null) {
    return null;
  }
  return (
    <section aria-label="conditions">
      <h5>Responsibility and loose ends</h5>
      <dl className="viewer-facts">
        {team ? (
          <div>
            <dt>Responsible</dt>
            <dd>
              <Link to={`unit:${team}`}>{team}</Link>
              {member ? <> · <Link to={`person:${member}`}>{designator(member)}</Link></> : null}
              {patient?.taken_up == null ? <strong> — not yet taken up: nobody acting</strong> : null}
            </dd>
          </div>
        ) : null}
        {outside ? (
          <div>
            <dt>Lies outside their service</dt>
            <dd><strong>in <Link to={`unit:${outside}`}>{outside}</Link></strong></dd>
          </div>
        ) : null}
        {Object.entries(facts).map(([fact, when]) => (
          <div key={fact}>
            <dt>{fact.replace(/-/g, " ")}</dt>
            <dd>
              {when.recorded !== undefined ? `recorded ${age(t - when.recorded)} ago` : "not in the record"}
              {lens === "truth" && when.true !== undefined ? `; so for ${age(t - when.true)}` : ""}
              {lens === "truth" ? `; known to ${(knowers[fact] ?? []).map(designator).join(", ") || "nobody"}` : ""}
            </dd>
          </div>
        ))}
        {level !== null ? (
          <div>
            <dt>True course</dt>
            <dd>{level.toFixed(1)} now{observed.length ? `; last observed ${observed.map((e) => str(e.payload.level)).join(", ")}` : "; never observed"}</dd>
          </div>
        ) : observed.length ? (
          <div>
            <dt>Observed</dt>
            <dd>{observed.map((e) => str(e.payload.level)).join(", ")}</dd>
          </div>
        ) : null}
      </dl>
      {open.length ? (
        <p>Open loops: {open.map((i) => `${str(i.what)} (${str(i.becomes)}, open ${age(t - Number(i.opened ?? t))})`).join("; ")}</p>
      ) : null}
      {kept.length ? (
        <p>Kept past need: {kept.map((k) => `${k.id} (${age(t - Number(k.need_ended))})`).join(", ")}</p>
      ) : null}
      {lapsed.length ? (
        <p>Dropped without a word: {lapsed.length} ({[...new Set(lapsed.map((e) => str(e.payload.due)))].join(", ")})</p>
      ) : null}
    </section>
  );
}

/** A person's message load in the last hour, and reading they owe (Truth lens). */
export function PersonLoad({ person, t, lens }: { person: Entity; t: number; lens: string }) {
  if (lens !== "truth") return null;
  const times = ((person.load_times as number[] | undefined) ?? []).filter((x) => x > t - 3600 && x <= t);
  const owed = Number(person.owed ?? 0);
  if (!times.length && !owed) return null;
  return (
    <p aria-label="message load">
      Told {times.length} thing{times.length === 1 ? "" : "s"} in the last hour{owed ? `; ${age(owed)} of reading owed` : ""}
    </p>
  );
}
