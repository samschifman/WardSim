# us-california — California, a region of the United States

Built in H65 (14 December 2026). It **extends `us-national`**: it states only what California
publishes, and `fills` says for every other national figure whether the national one stands in.
California's public data proved thin for this purpose (assumption g of the plan): the regional
standard is built from what there is, and a regional calibration will be partly fitted. Research
notes: `docs/full-hospital/research/findings/J/J2-california.md`.

## What it holds

**Who arrives (12 figures).** The share of a year's adult emergency visits that fall in each
calendar month (HCAI Hospital Utilization Trends, statewide, ages 19 and over, 2022-2024). The
figure is the mean of 2023 and 2024; the band is the lowest to highest of 2022-2024. California's
emergency department records leave out visits that end in admission to the same hospital, so the
cohort is visits **not admitted** (`not_passed: [bed-requested]`). The pattern is mild: July 8.8%,
February 7.5% (February is short), the rest 8.1-8.8%. The national standard has no monthly figure;
the simulator's month curve is flat and Assumed.

**What happens (2 figures)**, replacing the national ones of the same id: adult non-critical-care
beds occupied 78.9% (band 75.5-80.9%) and adult critical-care beds occupied 72.8% (70.4-75.4%),
NHSN, December 2025 to November 2026, jurisdiction CA.

**Stood in by the national figure (`use: parent`)**: the triage and reason mixes, the share
admitted and to critical care, outpatient non-attendance, and the critical-care stay — each with
its reason in `standard.yaml`.

## Hospital settings that differ: none written (no `inputs.yaml`)

California mandates licensed nurse-to-patient ratios (Title 22, §70217(a), opened at the Legal
Information Institute): critical care 1:2, step-down 1:3, telemetry 1:4, medical/surgical 1:5,
emergency department 1:4 (critical-care patients 1:2, critical trauma 1:1, at least two licensed
nurses and a registered nurse at triage), post-anaesthesia recovery 1:2, at all times.

The conditions hospital **already uses the California ratios** — the register's
`nurse_patient_ratio_icu` and `inpatient_nurse_staffing` rows cite §70217 — so
`hospital/ward-nurse-limit/value` is 5 and `hospital/critical-care-nurse-limit/value` is 2 in the
base packages. A California input would not differ, so none is written. (The national hospital
is therefore staffed to California's law; no national ratio exists to put in its place. J2.)

Two ratios do not map onto one address cleanly and are described here instead of guessed:

- **Emergency department 1:4.** It caps patients being treated per nurse at every moment; the
  simulator's settings are counts of nurses by shift
  (`hospital/staff-ed-1-emergency-nurse-day/value` 8, `.../night/value` 5) for 24 treatment bays.
  With every bay full, 1:4 needs 6 nurses; whether 5 at night breaks the rule depends on how many
  patients are in bays, which a run produces. Enforcing it needs a per-nurse limit in the
  emergency department like the wards' (proposed for `CHANGES_NEEDED.md` in J2), not a count.
- **Post-anaesthesia recovery 1:2.** `hospital/staff-theatres-1-recovery-nurse-theatre-day/value`
  is 4; whether that keeps 1:2 depends on how many patients are in recovery at once.
