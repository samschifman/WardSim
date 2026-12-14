// SPDX-License-Identifier: Apache-2.0
/** A colour for each FHIR resource type in a graph: categories only, none meaning good or bad. */
const PALETTE = ["#1f4e79", "#7a5195", "#2f7d6d", "#a05a2c", "#5c6b73", "#8a6d1d", "#3b6ea5", "#6b4f4f"];

export function colourOf(type: string, types: string[]): string {
  return PALETTE[Math.max(0, types.indexOf(type)) % PALETTE.length];
}
