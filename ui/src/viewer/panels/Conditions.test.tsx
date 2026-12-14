// SPDX-License-Identifier: Apache-2.0
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { LogEntry, State } from "../model/types";
import { PatientConditions, PersonLoad } from "./Conditions";
import { notable, trueLevel, waitReason } from "./conditionsModel";
import { PanelContext, type PanelContextValue } from "./context";

const HOUR = 3600;

function state(): State {
  return {
    seq: 1,
    truth: {
      patient: {},
      intention: {
        "intention/x/1": { id: "intention/x/1", subject: "x", status: "open", what: "follow-up", becomes: "line", opened: 0 },
        "intention/x/2": { id: "intention/x/2", subject: "x", status: "closed", what: "look", becomes: "message", opened: 0 },
      },
      case: { "case/x/1": { id: "case/x/1", subject: "x", status: "active" } },
      equipment: { "u/k-1": { id: "u/k-1", owner: "case/x/1", need_ended: 2 * HOUR } },
      person: {
        "t/r/day-1": { id: "t/r/day-1", knows: ["x|ready"] },
        "u/n/day-1": { id: "u/n/day-1", knows: [] },
      },
    },
    record: {},
  } as unknown as State;
}

const PATIENT = {
  id: "x",
  team: "t",
  team_member: "t/r/day-1",
  taken_up: null,
  outside: "u",
  facts: { ready: { true: HOUR } },
  course: { start: 0, worsens: 1, onset_at: HOUR, rate: 1 },
};

const HISTORY = [
  { seq: 1, simTime: 2 * HOUR, kind: "truth", payload: { event: "observed", subject: "x", level: 1.0 } },
  { seq: 2, simTime: 3 * HOUR, kind: "truth", payload: { event: "due_lapsed", subject: "x", due: "look" } },
  { seq: 3, simTime: 3 * HOUR, kind: "truth", payload: { event: "waiting_for", step: "go", why: "not_known", fact: "ready", role: "n" } },
] as unknown as LogEntry[];

function show(lens: string) {
  const value = { follow: () => {}, state: state() } as unknown as PanelContextValue;
  render(
    <PanelContext.Provider value={value}>
      <PatientConditions id="x" patient={PATIENT} state={state()} history={HISTORY} t={4 * HOUR} lens={lens} />
    </PanelContext.Provider>,
  );
}

describe("what part 2.5 adds to a patient's panel (M13)", () => {
  it("shows the team beside where they lie, marks a patient outside their service and with nobody acting, and loose ends", () => {
    show("truth");
    const section = screen.getByRole("region", { name: "conditions" });
    expect(section).toHaveTextContent("not yet taken up: nobody acting");
    expect(section).toHaveTextContent("Lies outside their service");
    expect(section).toHaveTextContent("Open loops: follow-up (line, open 4h");
    expect(section).not.toHaveTextContent("look (message");
    expect(section).toHaveTextContent("Kept past need: u/k-1");
    expect(section).toHaveTextContent("Dropped without a word: 1 (look)");
    // The Truth lens: who knows, and the true course beside what was observed.
    expect(section).toHaveTextContent("not in the record; so for 3h");
    expect(section).toHaveTextContent("known to");
    expect(section).toHaveTextContent("3.0 now; last observed 1");
  });

  it("under the Record lens shows nothing of who knows or the true course", () => {
    show("record");
    const section = screen.getByRole("region", { name: "conditions" });
    expect(section).not.toHaveTextContent("known to");
    expect(section).not.toHaveTextContent("now;");
    expect(section).toHaveTextContent("Observed");
  });

  it("says why a step waits, from the log", () => {
    expect(waitReason(HISTORY, "go")).toBe("not known, fact ready, role n");
    expect(trueLevel({ start: 0, worsens: 0 }, 99)).toBe(0);
    expect(trueLevel({ start: 0, worsens: 1, onset_at: 0, rate: 1, since: HOUR, base: 1, mode: 1 }, 5 * HOUR)).toBe(1);
  });

  it("shows a person's message load under the Truth lens only", () => {
    const person = { id: "p", load_times: [1.2 * HOUR, 1.5 * HOUR, 10], owed: 120 };
    const value = { follow: () => {} } as unknown as PanelContextValue;
    const { rerender } = render(
      <PanelContext.Provider value={value}><PersonLoad person={person} t={2 * HOUR} lens="truth" /></PanelContext.Provider>,
    );
    expect(screen.getByLabelText("message load")).toHaveTextContent("Told 2 things in the last hour; 2m of reading owed");
    rerender(<PanelContext.Provider value={value}><PersonLoad person={person} t={2 * HOUR} lens="record" /></PanelContext.Provider>);
    expect(screen.queryByLabelText("message load")).toBeNull();
  });
});

describe("found in the M13 browser check (CHANGES_NEEDED §15.5, §15.6)", () => {
  it("prefers the specific reason a step waits to the general one logged with it", () => {
    const both = [
      { seq: 1, simTime: 10, kind: "truth", payload: { event: "waiting_for", step: "go", why: "qualification_outside_team", role: "r", team: "t" } },
      { seq: 2, simTime: 20, kind: "truth", payload: { event: "waiting_for", step: "go", why: "qualification", role: "r" } },
    ] as unknown as LogEntry[];
    expect(waitReason(both, "go")).toBe("qualification outside team, role r, team t");
  });

  it("folds routine entries out of an activity list, keeping what happened", () => {
    const entry = (payload: Record<string, unknown>, kind = "truth") => ({ seq: 1, simTime: 0, kind, payload }) as unknown as LogEntry;
    expect(notable(entry({ event: "due", due: "look" }))).toBe(false);
    expect(notable(entry({ event: "noticed" }))).toBe(false);
    expect(notable(entry({ entityKind: "step", entityId: "s", after: {} }))).toBe(false);
    expect(notable(entry({ event: "trigger", level: 4 }))).toBe(true);
    expect(notable(entry({ event: "treated" }))).toBe(true);
    expect(notable(entry({ address: "Patient/x" }, "record"))).toBe(true);
  });
});
