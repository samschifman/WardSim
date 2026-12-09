# Assumptions made while building

The running list `DEVELOPMENT_PLAN.md` §0.3 requires. One row for every answer taken on Sam's
behalf during the build, so the whole list can be read at the review and any of it reversed.
Each row also appears in `DECISIONS.md` with an **[A]** mark.

A finding that goes **against a recorded decision** is flagged in the last column and listed first
in `REVIEW.md`.

| # | Date | Phase | The question | The answer taken | Why | What changes if it is wrong | Against a decision? |
|---|---|---|---|---|---|---|---|
| 1 | 2026-12-09 | H0 | Which of the research project's ten scripts come into the repository? | The four that derive a table from raw data. The register, dictionary and journey assemblers and the two quote re-checkers stay in the research project | Decision 5 brings in the analysis scripts so derived tables stay reproducible. The other six assemble editorial files from that project's own folders and a harness that is not here | Bring them in with their harness and input folders | No |
| 2 | 2026-12-09 | H0 | Where do run manifests live? | `content/runs/` | The plan says only "a `runs/` directory". Keeping manifests with the content they name keeps one mounted tree; run *bundles* (output) are elsewhere | Move the directory; nothing else depends on it yet | No |
| 3 | 2026-12-09 | H0 | What value does the new register row `lwbs_wait_curve` take? | No chance of leaving in the first 30 minutes; then 2% an hour at 1 h rising linearly to 10% an hour at 4 h; scaled by 0 for triage levels 1–2, 0.5 for level 3, 1.0 for levels 4–5. Marked Assumed, no source | H21 needs an input and the register had only its outcome (`lwbs_rate`). No research pass was possible inside the build | Replace the row's value after a research pass. It is data, not code | No |
| 4 | 2026-12-09 | H0 | How do the research scripts get their dependencies without burdening CI? | A `research` dependency group (numpy, pandas), not installed by default | They are run rarely and by hand; CI only lints and type-checks them | Add the group to the default install | No |
| 5 | 2026-12-09 | H0 | How is "writes only to `working/`" enforced? | Each script refuses an output path that is not under a directory named `working` | A convention would be broken by the first mistyped path | Relax the check | No |
| 6 | 2026-12-09 | H0 | How does the engine image get the new packages? | The engine service (`wardsim-sim`) declares the four engine packages as dependencies | The image installs that one package and its dependencies; this also matches H3, where the same service hosts either engine | Give the new engine its own service and image | No |
