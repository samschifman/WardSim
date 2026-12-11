// SPDX-License-Identifier: Apache-2.0
/** The lists the viewer offers beside the board (H51). */
export type ListName = "patients" | "staff" | "equipment" | "requests" | "agents" | "activity";
export const LISTS: { name: ListName; label: string }[] = [
  { name: "patients", label: "Patients" },
  { name: "staff", label: "Staff" },
  { name: "equipment", label: "Equipment" },
  { name: "requests", label: "Requests" },
  { name: "agents", label: "Agents" },
  { name: "activity", label: "Activity" },
];
