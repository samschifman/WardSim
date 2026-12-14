# SPDX-License-Identifier: Apache-2.0
"""The package exists and imports cleanly (H0)."""

import importlib


def test_package_imports() -> None:
    module = importlib.import_module("wardsim_plugins")
    assert module.__doc__
