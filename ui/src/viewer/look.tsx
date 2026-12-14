// SPDX-License-Identifier: Apache-2.0
/** What every mark on the page needs to draw itself (V1, V2): what is selected, so it can show
 * it, and the acuity need's values in order, most urgent first, for the colour ramp. Colour is
 * never the only signal: a selected mark is also ringed and bold, an acuity also a numeral. */
import { createContext, useContext } from "react";

export interface Look {
  selection: string | null;
  acuityValues: string[];
}

export const LookContext = createContext<Look>({ selection: null, acuityValues: [] });

/** Whether `selection` is the one selected. */
export function useSelected(selection: string): boolean {
  return useContext(LookContext).selection === selection;
}

/** The step of the five-colour acuity ramp a value takes, 1 the most urgent; 0 if unknown. */
export function useAcuityStep(value: string | null | undefined): number {
  const { acuityValues } = useContext(LookContext);
  return acuityStep(acuityValues, value);
}

export function acuityStep(values: string[], value: string | null | undefined): number {
  if (value == null) return 0;
  const at = values.indexOf(String(value));
  if (at < 0) return 0;
  if (values.length <= 5) return at + 1;
  // More values than colours: spread over the ramp, most and least urgent at either end.
  return 1 + Math.round((at / (values.length - 1)) * 4);
}
