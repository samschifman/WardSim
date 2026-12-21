// SPDX-License-Identifier: Apache-2.0
/** How the Record pages write times and codes (0.10.1, 31.6, 31.7, 30.16): the simulated time as
 * the viewer writes it, never raw; a code by the record's own text or display. */
import { formatClock } from "../viewer/timeline/clock";

/** A record time as the viewer writes the clock: "Tue, 2 Mar 2027 22:10". */
export function recordTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  return Number.isNaN(Date.parse(iso)) ? iso : formatClock(iso, 0);
}

/** A shorter form, for a column heading: "Tue 2 Mar 22:10". */
export function shortTime(iso: string | null | undefined): string {
  if (!iso || Number.isNaN(Date.parse(iso))) return iso ?? "—";
  const at = new Date(iso);
  const day = at.toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" }).replace(",", "");
  const time = at.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "UTC" });
  return `${day} ${time}`;
}

/** A date of birth as "14 Feb 1951", with the age at `now` if known. */
export function bornWords(birthDate: string | null | undefined, now?: string | null): string {
  if (!birthDate) return "—";
  const born = new Date(birthDate);
  if (Number.isNaN(born.getTime())) return birthDate;
  const day = born.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
  const at = now ? new Date(now) : null;
  if (!at || Number.isNaN(at.getTime())) return day;
  let years = at.getUTCFullYear() - born.getUTCFullYear();
  if (at.getUTCMonth() < born.getUTCMonth() || (at.getUTCMonth() === born.getUTCMonth() && at.getUTCDate() < born.getUTCDate())) years -= 1;
  return `${day} (${years})`;
}

export interface Concept {
  text?: string;
  coding?: { system?: string; code?: string; display?: string }[];
}

/** A concept as the record names it: its text, else its first display. A code the record gives
 * no words for is shown as a code, so it is seen and can be put right (30.16). */
export function conceptWords(c: Concept | null | undefined): string {
  if (!c) return "—";
  if (c.text) return c.text;
  const named = c.coding?.find((x) => x?.display);
  if (named?.display) return named.display;
  const code = c.coding?.find((x) => x?.code)?.code;
  return code ? `code ${code} (no words in the record)` : "—";
}

export interface Name {
  given?: string[];
  family?: string;
  prefix?: string[];
  text?: string;
}

/** "Given Family", with any prefix. */
export function personName(names: Name[] | undefined): string {
  const n = names?.[0];
  if (!n) return "—";
  if (n.text) return n.text;
  return [n.prefix?.join(" "), n.given?.join(" "), n.family].filter(Boolean).join(" ") || "—";
}

/** "Family, Given", for a sorted list. */
export function sortedName(names: Name[] | undefined): string {
  const n = names?.[0];
  if (!n) return "—";
  return n.family ? `${n.family}${n.given?.length ? `, ${n.given.join(" ")}` : ""}` : personName(names);
}

/** A status or category from FHIR's own code systems: its words if the record has them, else its
 * code, which is itself a word ("active", "encounter-diagnosis"). */
export function codeWords(c: Concept | null | undefined): string {
  return c?.text ?? c?.coding?.find((x) => x?.display)?.display ?? c?.coding?.find((x) => x?.code)?.code ?? "";
}
