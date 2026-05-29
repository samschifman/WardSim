# SPDX-License-Identifier: Apache-2.0
"""api entrypoint (stub).

Proves the shared contracts import cleanly into the service. The real FastAPI app (REST + SSE +
MCP, FHIR proxy, command validation) lands in DEVELOPMENT_PLAN Phases 7–8.
"""

from __future__ import annotations

from wardsim_contracts import CommandName


def supported_commands() -> list[str]:
    """The agent command catalog this API will expose (ARCHITECTURE §8)."""
    return [c.value for c in CommandName]


def main() -> int:
    print("wardsim api (stub) — command catalog: " + ", ".join(supported_commands()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
