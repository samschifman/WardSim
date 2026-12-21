// SPDX-License-Identifier: Apache-2.0
/**
 * A score's shade, by the hospital's own published rule (0.10.1; decision 436). The rule and the
 * codes a score is written under come from the run's layout, which the engine reads from content:
 * nothing here names a score or a number. A shade restates the rule; it judges nobody, and the
 * figure is always shown with it.
 */
import type { CallingRule, Layout, ScoreDefinition } from "./types";

export type Shade = "score-call" | "score-review" | null;

/** The score an Observation's codes are, if any the layout names. */
export function scoreOf(layout: Layout | null | undefined, coding: { system?: string; code?: string }[] | undefined): ScoreDefinition | null {
  if (!layout?.scores || !coding) return null;
  return layout.scores.find((s) => s.codes.some((c) => coding.some((x) => x.code === c.code && (!c.system || x.system === c.system)))) ?? null;
}

/** The rule for a score: a unit's own if given and it has one; otherwise the rule every unit
 * that calls by that score shares, if they all share one; otherwise none. */
export function ruleFor(layout: Layout | null | undefined, score: string | null | undefined, unit?: string | null): CallingRule | null {
  if (!layout?.calls || !score) return null;
  const rules = layout.calls.filter((c) => c.score === score);
  if (unit) {
    const own = rules.find((c) => c.unit === unit);
    if (own) return own;
  }
  if (!rules.length) return null;
  const first = rules[0];
  return rules.every((r) => r.review === first.review && r.call === first.call) ? first : null;
}

/** The shade for a total under a rule. */
export function shadeOf(total: number | null | undefined, rule: CallingRule | null): Shade {
  if (total == null || !rule || !Number.isFinite(total)) return null;
  if (total >= rule.call) return "score-call";
  if (rule.review != null && total >= rule.review) return "score-review";
  return null;
}

/** The words for the key under a shaded score, from the rule itself. */
export function shadeKey(rule: CallingRule): { shade: Exclude<Shade, null>; words: string }[] {
  return [
    ...(rule.review != null ? [{ shade: "score-review" as const, words: `${rule.review} or more: the ward asks for a review` }] : []),
    { shade: "score-call" as const, words: `${rule.call} or more: the ward calls the team` },
  ];
}
