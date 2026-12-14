# SPDX-License-Identifier: Apache-2.0
"""How the viewer draws a hospital: layout.yaml, its checks, and the default (H40)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from wardsim_content import ContentLibrary, PackageKind, check_package, layout_of

FIXTURES = Path(__file__).parent / "fixtures" / "content"
CONTENT = Path(__file__).resolve().parents[3] / "content"
H = PackageKind.HOSPITAL
SPDX = "# SPDX-License-Identifier: Apache-2.0\n"


@pytest.mark.parametrize("hospital", ["community-200", "community-200-fast-track"])
def test_the_layout_check_passes_for_both_hospital_packages(hospital: str) -> None:
    library = ContentLibrary(CONTENT)
    package = library.package(H, hospital)
    assert package.layout is not None
    assert check_package(package, library.vocabularies()) == []
    drawn = {u.unit for u in package.layout.board}
    assert drawn == {u.id for u in package.hospital.units}  # type: ignore[union-attr]


def test_a_hospital_with_no_layout_file_gets_a_usable_default() -> None:
    library = ContentLibrary(FIXTURES)
    package = library.package(H, "fixture-a")
    assert package.layout is None
    drawn = layout_of(package)
    assert [u.unit for u in drawn.board] == [u.id for u in package.hospital.units]  # type: ignore[union-attr]
    cells = {(u.at.col, u.at.row) for u in drawn.board}
    assert len(cells) == len(drawn.board)  # no two units in one cell
    assert all(u.places for u in drawn.board)  # every kind of place has words
    assert drawn.strips and {c.section for c in drawn.chart} >= {"encounters", "results"}


def broken(tmp_path: Path, layout: dict[str, object]) -> list[str]:
    content = tmp_path / "content"
    shutil.copytree(FIXTURES, content)
    (content / "hospitals" / "fixture-a" / "layout.yaml").write_text(SPDX + yaml.safe_dump(layout))
    library = ContentLibrary(content)
    return [
        p.message for p in check_package(library.package(H, "fixture-a"), library.vocabularies())
    ]


@pytest.mark.parametrize(
    ("layout", "said"),
    [
        ({"board": [{"unit": "nowhere", "at": {"col": 1, "row": 1}}]}, "unknown unit"),
        (
            {
                "board": [
                    {
                        "unit": "back-1",
                        "at": {"col": 1, "row": 1},
                        "places": [{"kind": "x", "label": "X", "one": "x"}],
                    }
                ]
            },
            "place kind",
        ),
        ({"acuity": "no-such-need"}, "not a need"),
        ({"devices": [{"kind": "no-such-device", "label": "N", "one": "n"}]}, "device kind"),
        ({"strips": [{"label": "S", "unit": "back-1", "form": "queue", "role": "nobody"}]}, "role"),
    ],
)
def test_a_layout_that_names_what_is_not_there_is_refused(
    tmp_path: Path, layout: dict[str, object], said: str
) -> None:
    problems = broken(tmp_path, layout)
    assert any(said in p for p in problems), problems
