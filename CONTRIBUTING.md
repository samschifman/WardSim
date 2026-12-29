<!-- SPDX-License-Identifier: Apache-2.0 -->
# Contributing to WardSim

Thanks for helping build WardSim. This guide covers the conventions and the local workflow.
Read [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) first; it is
authoritative for the design. [`docs/README.md`](docs/README.md) lists every document.

## Licensing & the SPDX header convention

WardSim is licensed under **Apache-2.0** (see [LICENSE](LICENSE)). To keep provenance clear,
**every source file must begin with an SPDX identifier**, using the file's comment syntax:

- Python (`.py`): `# SPDX-License-Identifier: Apache-2.0`
- TypeScript / JavaScript (`.ts`, `.tsx`, `.js`, `.jsx`): `// SPDX-License-Identifier: Apache-2.0`
- Markdown (`.md`): `<!-- SPDX-License-Identifier: Apache-2.0 -->`
- YAML (`.yml`, `.yaml`): `# SPDX-License-Identifier: Apache-2.0`

The check is enforced in CI for **code and config sources** (`.py`, `.ts`, `.tsx`, `.js`, `.jsx`,
`.mjs`, `.cjs`, `.yml`, `.yaml`): `python scripts/check_license_headers.py` (also
`make check-licenses`). Markdown/prose, JSON, lockfiles, generated artifacts,
vendored/`node_modules` content, and empty marker files (e.g. `py.typed`) are exempt — headers on
docs are encouraged but not required. See the script for the exact rules.

When you copy or adapt third-party code, preserve its license and record it in [NOTICE](NOTICE).
Only OSI-approved, fully open-source dependencies are permitted ([`docs/DEPENDENCIES.md`](docs/DEPENDENCIES.md), "The rule: open source only").

## Toolchain

| Area | Tooling | Version |
|---|---|---|
| Backend | Python + `uv` + `ruff` + `mypy` + `pytest` | Python **3.12** |
| Frontend | Node + `pnpm` + Vite + `vitest` + ESLint | Node **20 LTS** |

The repo is a **uv workspace** (`pyproject.toml` at the root) with members under `engine/`,
`shared/`, `services/`, and the outsiders `judge/`, `calibrator/` and `trial/`. Packages import
the shared contracts via the workspace.

## Local workflow

```bash
make install        # uv sync + pnpm install
make lint           # ruff check + eslint
make format         # ruff format
make typecheck      # mypy
make test           # pytest + vitest
make check-licenses # SPDX header check
make schema         # regenerate wardsim_contracts JSON Schema
make ci             # everything CI runs, locally
```

## The tests

Three tiers. Only the first runs on a pull request.

| Tier | What | How to run it | Where it runs |
|---|---|---|---|
| The suite | Everything not marked below; about three minutes on a laptop | `make test` (`make test-python TESTS="content"` for some) | Every push and pull request, in three jobs (content; services; engine and the outsiders) |
| The slow tier (`@pytest.mark.slow`) | Long runs and whole calibrations, each for something no quicker test shows (decision 470 has the list and why each stays): the wards' tolerance bands over six weeks (`content/tests/test_wards.py`), the department's shape over two weeks (`test_community_200.py`), the calibrated clinical set-up over three seeds (`test_clinical.py`), six days of the clinical hospital under two hash seeds (`test_same_week_in_any_process.py`), the shipped manifests run through the host from empty and from the warm-up's snapshot (`test_community_200.py`, `test_starting_full.py`), the log rebuilt at fifty moments (`test_log_is_complete.py`), the calibrator end to end, its population stage, and a stuck run that hangs. A test's ceiling here is 1500 s, set in the `Makefile` | `make test-slow` | Nightly on `main` (`.github/workflows/nightly.yml`), and by hand before a release (Actions, Nightly, Run workflow) |
| The real stack (`integration`, `nats`) | The engine as a process over real NATS; the stored event stream catching up; the two calls production makes to HAPI FHIR (`upsert`, emptying the server) | `WARDSIM_TEST_FHIR_BASE_URL=… NATS_URL=… make test-integration`, against a HAPI (with WardSim's settings, as in `.github/workflows/nightly.yml`) and a NATS (with JetStream) started for it. The address has no default and is never `FHIR_BASE_URL`: the test empties the FHIR server, so **never point it at the development stack** | Nightly, against containers started for the job |

Rules for a test (decision 397 says when one stays):

- **Wait for a state or an event, never for a length of time** (`wait_until` from
  `testing/wardsim_testing.py`; `waitFor` and fake timers in the UI). No assertion on how long
  something took.
- **End everything a test starts**: hosts (the `make_host` fixture, or `EngineHost.close()`),
  servers, threads, processes. A test whose engine threads outlive it fails.
- **Pin a value only when the value is the contract**, and say so beside it. Lists meant to grow
  are checked as "at least" or "every one that exists".
- **A test of a document runs its examples**; it does not match the document's wording.
- **A flaky test is fixed or removed the day it is seen.** It is never retried, skipped or
  quarantined.
- **A new test of more than ten seconds goes in the slow tier**, or the commit says why not.
- **A regression test lives in its feature's file**, under a name that says what it protects, not
  in a file named after the review that found the defect.

The one deliberate pin of runs is `content/tests/test_runs_unchanged.py`: the shipped manifests'
runs must stay byte-identical. When a change is meant to change a run, re-pin it and say why
in the commit: `WARDSIM_REBASE_DIGESTS=1 uv run pytest content/tests/test_runs_unchanged.py`.

## Conventions

- **Contracts are the source of truth.** Cross-service shapes (events, commands, run state,
  metrics) live in `shared/wardsim_contracts` and are exported to JSON Schema. Change the
  contract there, regenerate schema (`make schema`), and update consumers — don't redefine
  shapes ad hoc in a service.
- **Match the surrounding code** — naming, structure, and comment density.
- **Tests** accompany behavior changes. Keep `make ci` green.
- **Follow the guides:** FHIR work follows the guide's
  [`terminology.md`](docs/fhir-ig/input/pagecontent/terminology.md) (no code is used until
  it has been verified); content follows [`docs/DOMAIN.md`](docs/DOMAIN.md) and must be
  researched and realistic, every number tracing to a row of
  [`docs/research/parameter-register.csv`](docs/research/parameter-register.csv).
- **The simulator does not judge.** No agent, model, score or target goes into `engine/`,
  `services/` or `shared/`, and no kind of unit or service is named there; what a hospital is
  lives in `content/`.

## Commits & PRs

- Keep changes scoped; reference the plan phase or the `docs/CHANGES_NEEDED.md` item in the PR.
- Ensure `make ci` passes before opening a PR.
