// SPDX-License-Identifier: Apache-2.0
import { createContext } from "react";

/** While following a live run, how often a held list takes the latest rows, in milliseconds:
 * often enough not to go stale, seldom enough not to re-sort under its reader (U18). */
export const ListRefresh = createContext<number | null>(null);
