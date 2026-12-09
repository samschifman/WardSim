# Progress

The running record of the build (`DEVELOPMENT_PLAN.md` §0.5). One section per phase: its status,
the result of each acceptance check, its checkpoint commit, any fallback taken, and anything that
needs Sam.

**A session that starts mid-plan:** read this file, `ASSUMPTIONS.md` and `git log`, find the first
phase not marked **done**, and continue from there. Do not ask where to begin.

## Summary

| Phase | Status | Checkpoint commit |
|---|---|---|
| H0 | done | `84ff0d7`, plus a follow-up fixing line endings of the research tables |
| H1 | in progress | |

## Needs Sam

Nothing blocking. Items for the review:

- **Before this branch is ever pushed:** confirm the derived tables under `research/tables/` may be
  published. On inspection they are computed from a public-use file (NHAMCS), a public API
  (openFDA), a public table (BLS), and hand transcriptions of published documents (HCUP summary
  statistics, one journal article). No licensed record-level data was used. See
  `research/analysis/README.md`.

---

## H0 — Branch, layout, tooling, and the research scripts

**Status: done** · 9 December 2026

**Built**

- Version `0.6.0` across the workspace, the four existing packages, `wardsim_contracts.__version__`
  and the UI.
- Four new packages, empty but importable and type-clean: `engine/wardsim_kernel`,
  `engine/wardsim_world`, `engine/wardsim_plugins`, `engine/wardsim_content`.
- `content/` with `vocabulary/`, `hospitals/`, `populations/`, `behaviours/`, `disruptions/` and
  `runs/`, each with a README until its format exists.
- Tooling: the four packages are in the uv workspace, ruff `src`, pytest `testpaths`, and mypy (in
  `make typecheck` and in the CI workflow). The licence-header check already walks the whole
  repository, so `engine/` and `content/` are covered without a change.
- Container build: the engine service depends on the four packages, so its image carries them; the
  image already copies the repository, so `content/` is in it at `/app/content`
  (`WARDSIM_CONTENT_DIR` in compose). Mounting content from outside is H26.
- Research: four analysis scripts in `research/analysis/` with a README of sources and terms;
  `research/register-roles.csv`; `research/journey-row-parts.csv`; one row added to the register
  and the dictionary (`lwbs_wait_curve`).
- `ASSUMPTIONS.md`, this file, and `STRESS.md`.

**Acceptance**

| Check | Result |
|---|---|
| `make ci` green with the four empty packages present | **Pass** |
| `ASSUMPTIONS.md` and `PROGRESS.md` exist | **Pass** |
| The design documents are in a local commit; nothing pushed | **Pass** (this commit) |
| `register-roles.csv` has exactly one role for each register row | **Pass** — 83 rows: the original 82 plus `lwbs_wait_curve`. 41 input, 11 stand-in input, 24 comparison figure, 7 not modelled |
| Every analysis script runs from a documented raw input and reproduces the committed table byte for byte into `working/` | **Pass** — `B1`–`B6`, `G` and `F6` compared identical with `diff -rq`. `fit_nis_los.py` reproduces the fitted values quoted in the register (mu 1.1546, sigma 1.0163) |
| `git status` clean after running them | **Pass** — output goes only to `working/`, which is ignored; the scripts refuse any other output path |

**Notes**

- The register now has 83 rows. Documents written before H0 say 82.
- Node on this machine is 26; CI pins 20. The UI lint, type-check and tests pass on 26.
- The engine image was built with podman and the four packages import inside it; `content/` is at
  `/app/content`.
- `.gitattributes` marks the research CSV files `-text`: some carry CRLF line endings, and the
  byte-for-byte comparison with the scripts' output depends on git leaving them alone.
