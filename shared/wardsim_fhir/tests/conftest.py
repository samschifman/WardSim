# SPDX-License-Identifier: Apache-2.0
"""Pytest configuration for wardsim_fhir tests."""

from __future__ import annotations

import pytest


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "integration: requires running HAPI FHIR (compose stack)")
