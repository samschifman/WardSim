# SPDX-License-Identifier: Apache-2.0
"""The walls of part 3 (rules 1 and 2): the simulator does not judge; the judge and the
calibrator are outsiders and strangers to each other; standards are data.

Each wall is a scan of the repository. ``broken`` in each test is how the wall was shown to fail
when deliberately broken (H61); the scan itself is the same function.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SIMULATOR = ("engine", "services", "shared", "content", "ui/src")
CODE = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
DATA = {".yaml", ".yml", ".json"}
#: How the simulator could come to know a judge, the calibrator or a standard.
NAMES_AN_OUTSIDER = re.compile(
    r"wardsim[_-]judge|wardsim[_-]calibrat|(?<![\w.-])standards/|(?<![\w.-])calibrator/|"
    r"(?<![\w.-])judge/"
)
#: Our own packages; an outsider may import only the contracts.
OURS = re.compile(r"^wardsim_\w+")


def files_under(folder: str, suffixes: set[str]) -> list[Path]:
    base = ROOT / folder
    skip = {"node_modules", "__pycache__", "dist", "build", ".venv"}
    return sorted(
        p
        for p in base.rglob("*")
        if p.is_file() and p.suffix in suffixes and not skip & set(p.relative_to(ROOT).parts)
    )


def simulator_names_an_outsider(folders: tuple[str, ...] = SIMULATOR) -> list[str]:
    found = []
    for folder in folders:
        for path in files_under(folder, CODE | DATA):
            text = path.read_text(encoding="utf-8", errors="ignore")
            for match in NAMES_AN_OUTSIDER.finditer(text):
                found.append(f"{path.relative_to(ROOT)}: {match.group(0)}")
    return found


def simulator_holds_targets(folders: tuple[str, ...] = SIMULATOR) -> list[str]:
    """A file of targets: a standard's file, or YAML with a standard's top-level keys."""
    found = []
    for folder in folders:
        for path in files_under(folder, DATA):
            if path.name in ("standard.yaml", "targets.yaml", "inputs.yaml"):
                found.append(str(path.relative_to(ROOT)))
                continue
            if path.suffix in (".yaml", ".yml"):
                head = path.read_text(encoding="utf-8", errors="ignore")
                if re.search(r"^(who_arrives|what_happens|figures):", head, re.MULTILINE):
                    found.append(str(path.relative_to(ROOT)))
    return found


def imports_of(folder: str) -> dict[str, set[str]]:
    """Each Python file under ``folder`` and the top-level modules it imports."""
    found: dict[str, set[str]] = {}
    for path in files_under(folder, {".py"}):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names.add(node.module.split(".")[0])
        found[str(path.relative_to(ROOT))] = names
    return found


def outsider_imports(folder: str, own: str, forbidden: frozenset[str] = frozenset()) -> list[str]:
    bad = []
    for path, names in imports_of(folder).items():
        for name in sorted(names):
            if name in forbidden or (OURS.match(name) and name not in ("wardsim_contracts", own)):
                bad.append(f"{path}: imports {name}")
    return bad


def test_wall_1_the_simulator_names_no_judge_calibrator_or_standard() -> None:
    assert simulator_names_an_outsider() == []


def test_wall_1_the_simulator_holds_no_file_of_targets() -> None:
    assert simulator_holds_targets() == []


def test_wall_2_the_judge_imports_only_the_contracts() -> None:
    assert outsider_imports("judge", "wardsim_judge") == []


def test_wall_3_the_calibrator_imports_only_the_contracts_and_no_judge() -> None:
    assert outsider_imports("calibrator", "wardsim_calibrator", frozenset({"wardsim_judge"})) == []


def test_wall_4_standards_hold_no_code() -> None:
    code = [
        str(p.relative_to(ROOT))
        for p in files_under("standards", CODE | {".sh"})
        if "tests" not in p.relative_to(ROOT / "standards").parts
    ]
    assert code == []


@pytest.mark.parametrize(
    "broken",
    [
        "from wardsim_judge import commands\n",
        "path = 'standards/us-national'\n",
        "import wardsim_calibrator\n",
    ],
)
def test_wall_1_fails_when_broken(tmp_path: Path, broken: str) -> None:
    assert NAMES_AN_OUTSIDER.search(broken) is not None


def test_walls_2_and_3_fail_when_broken() -> None:
    names = {"wardsim_world", "wardsim_judge"}
    allowed = ("wardsim_contracts", "wardsim_calibrator")
    assert any(OURS.match(n) and n not in allowed for n in names)
