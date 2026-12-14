# Run manifests

One file per run definition (format: phase H8). A manifest names one hospital, one population
and one behaviour package, a length and a start date, and optionally a seed, disruptions,
overrides and a warm-up.

- `hospital-{two,four}-weeks-<behaviour>` (H44): the whole hospital with each behaviour package.
- `hospital-four-weeks-disrupted` (H44): the whole hospital with every script in
  `content/disruptions/`.
- `ed-*` (part 1): the same hospital under the names part 1 gave its runs, when only the emergency
  department was modelled. They are kept because tests and findings refer to them.
- `community-200-warm-up`: the warm-up whose snapshot a run can start from.
