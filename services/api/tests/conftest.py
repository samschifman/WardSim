# SPDX-License-Identifier: Apache-2.0
"""Shared set-up for the API's tests."""

from __future__ import annotations

from collections.abc import Iterator

import pytest


@pytest.fixture(autouse=True)
def _no_stamps_unless_asked(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tests that count calls to the engine see only their own: the run stamp on every answer
    (H37) is tested on its own, in test_run_stamp.py."""
    monkeypatch.setenv("WARDSIM_STAMP_ANSWERS", "0")


@pytest.fixture(autouse=True)
def _fresh_app_state() -> Iterator[None]:
    """Every test sees the app as if it had just started: the FHIR gateway, its HTTP client, the
    token verifier and the attachments cache are made again for it, never one an earlier test
    bound to its own fake server (the test clean-up, 16 December 2026)."""
    from wardsim_api.main import app

    def clear() -> None:
        for name in ("fhir_gateway", "fhir_http", "verifier", "attachments_cache"):
            setattr(app.state, name, None)

    clear()
    yield
    clear()
