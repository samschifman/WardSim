# SPDX-License-Identifier: Apache-2.0
"""Shared set-up for the API's tests."""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _no_stamps_unless_asked(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tests that count calls to the engine see only their own: the run stamp on every answer
    (H37) is tested on its own, in test_run_stamp.py."""
    monkeypatch.setenv("WARDSIM_STAMP_ANSWERS", "0")
