# Run manifests

One file per run definition (format: phase H8). A manifest names one hospital, one population
and one behaviour package, a length and a start date, and optionally a seed, disruptions,
overrides and a warm-up.

- `hospital-{two,four}-weeks-<behaviour>` (H44): the whole hospital with each behaviour package.
- `hospital-four-weeks-disrupted` (H44): the whole hospital with every script in
  `content/disruptions/`.
- `hospital-two-weeks-clinical` and `hospital-week-clinical-demonstration` (part 5): the patient who
  changes, calibrated and demonstration. Their wards are still filling when the measured week begins.
- `hospital-week-clinical-settled` and `hospital-week-clinical-demonstration-settled` (0.11.0): the
  same two hospitals for a week after a fourteen-day warm-up, so the week is level. **For new work use
  these**. All four give other runs from 0.12.0 than before (decision 491): compare with an earlier run
  on the release it was made on.
  `level-weeks.json` says how level, and on which seeds a test holds it
  (`docs/findings/part6/check2-does-it-settle.md`).
- `ed-*` (part 1): the same hospital under the names part 1 gave its runs, when only the emergency
  department was modelled. They are kept because tests and findings refer to them.
- `community-200-warm-up`: the warm-up whose snapshot a run can start from.
