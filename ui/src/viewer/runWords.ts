// SPDX-License-Identifier: Apache-2.0
/** How the run list writes when a run was made and how long it is (0.10.1, U3). */
/** When a run was made, in the reader's own time: "Today 09:12" or "18 Dec 19:05". */
export function madeWords(iso: string | null | undefined, now = new Date()): string {
  if (!iso) return "—";
  const at = new Date(iso);
  if (Number.isNaN(at.getTime())) return "—";
  const time = at.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
  if (at.toDateString() === now.toDateString()) return `Today ${time}`;
  const day = at.toLocaleDateString("en-GB", { day: "numeric", month: "short", ...(at.getFullYear() !== now.getFullYear() ? { year: "numeric" } : {}) });
  return `${day} ${time}`;
}

/** A run's length in days and hours: "7 d", "4 d 6 h", "5 h". */
export function lengthWords(seconds: number | null | undefined): string {
  if (seconds == null || !Number.isFinite(seconds)) return "—";
  const d = Math.floor(seconds / 86400);
  const h = Math.floor((seconds % 86400) / 3600);
  if (d > 0) return h > 0 ? `${d} d ${h} h` : `${d} d`;
  if (h > 0) return `${h} h`;
  return `${Math.round(seconds / 60)} min`;
}
