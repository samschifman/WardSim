# SPDX-License-Identifier: Apache-2.0
"""A standard's digest covers what a judge reads, not its documentation (decision 395)."""

from __future__ import annotations

from pathlib import Path

from wardsim_calibrator.hospital import folder_digest


def _standard(folder: Path) -> Path:
    folder.mkdir()
    (folder / "standard.yaml").write_text("standard: s\nfigures:\n  - id: a\n    value: 4\n")
    (folder / "sources.csv").write_text("id,opened\nx,2026-12-16\n")
    (folder / "README.md").write_text("# s\n")
    return folder


def test_a_readme_or_a_comment_does_not_change_a_standards_digest(tmp_path: Path) -> None:
    folder = _standard(tmp_path / "s")
    before = folder_digest(folder)
    (folder / "README.md").write_text("# s\n\nNotes, and a path that moved.\n")
    (folder / "notes.markdown").write_text("more\n")
    (folder / "standard.yaml").write_text(
        "# a comment\nstandard: s\nfigures:\n- {id: a, value: 4}\n"
    )
    assert folder_digest(folder) == before


def test_a_value_or_a_source_changes_a_standards_digest(tmp_path: Path) -> None:
    folder = _standard(tmp_path / "s")
    before = folder_digest(folder)
    (folder / "standard.yaml").write_text("standard: s\nfigures:\n  - id: a\n    value: 5\n")
    changed = folder_digest(folder)
    assert changed != before
    (folder / "sources.csv").write_text("id,opened\nx,2026-12-17\n")
    assert folder_digest(folder) != changed


def test_the_order_of_a_mapping_changes_a_standards_digest(tmp_path: Path) -> None:
    """Order is kept, never sorted: where order is read, it is behaviour (decision 395)."""
    folder = _standard(tmp_path / "s")
    before = folder_digest(folder)
    (folder / "standard.yaml").write_text("figures:\n  - id: a\n    value: 4\nstandard: s\n")
    assert folder_digest(folder) != before
