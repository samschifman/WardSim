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
