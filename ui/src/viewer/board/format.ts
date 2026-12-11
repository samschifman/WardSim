// SPDX-License-Identifier: Apache-2.0
/** Plain helpers for drawing a unit (H49). */

/** How many of a row become a bar with counts instead of dots or squares. */
export const MANY = 40;

/** A wait's age as a continuous shade: lighter for a short wait, darker for a long one, with no
 * threshold anywhere. Six simulated hours reaches the darkest. */
export function ageShade(seconds: number): string {
  const share = Math.max(0, Math.min(1, seconds / (6 * 3600)));
  const lightness = Math.round(96 - share * 38);
  return `hsl(220, 18%, ${lightness}%)`;
}

export function age(seconds: number): string {
  const m = Math.round(seconds / 60);
  return m >= 60 ? `${Math.floor(m / 60)}h ${m % 60}m` : `${m}m`;
}

/** A code shown as words: its first letter capitalised, hyphens as spaces — "Emergency nurse". */
export function capitalise(code: string): string {
  const words = code.replace(/[-_]/g, " ");
  return words.charAt(0).toUpperCase() + words.slice(1);
}
