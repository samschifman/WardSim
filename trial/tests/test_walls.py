# SPDX-License-Identifier: Apache-2.0
"""The walls of part 4 (rules 1 and 2).

Rule 1: the trial runner imports the contracts and nothing else of WardSim's, and nothing imports
it; the simulator never names it. Rule 2: WardSim knows almost nothing about what is attached:
nothing under the simulator, the judge or the runner names a model, a token count, a cost or a
number of agents (decision T2). ``test_*_fails_when_broken`` shows each scan finds what it is
for.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SIMULATOR = ("engine", "services", "shared", "content", "ui/src")
KNOWS_NOTHING = (*SIMULATOR, "judge", "trial")
CODE = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
DATA = {".yaml", ".yml", ".json"}
OURS = re.compile(r"^wardsim_\w+")
NAMES_THE_RUNNER = re.compile(
    r"wardsim_trial|wardsim-trial (check|plan|run|resume|add-seeds|judge|report)|(?<![\w./-])trial/"
)
#: What an attached system is made of, which WardSim must not know (T2).
ABOUT_THE_SYSTEM = re.compile(
    r"\bllms?\b|language[ _-]model|\bopenai\b|\banthropic\b|\bgpt-?\d|\bclaude\b|"
    r"tokens?[ _-]?(count|used|usage)|(prompt|completion)[ _-]tokens|"
    r"\bnum(ber)?[ _-]?(of[ _-])?agents\b|\bagent[ _-]?count\b|"
    r"\bcost[ _-]?(usd|per[ _-]token)\b|\bmodel[ _-]?name\b",
    re.IGNORECASE,
)
SKIP = {"node_modules", "__pycache__", "dist", "build", ".venv", "tests"}


def files_under(folder: str, suffixes: set[str], skip: set[str] = SKIP) -> list[Path]:
    base = ROOT / folder
    return sorted(
        p
        for p in base.rglob("*")
        if p.is_file() and p.suffix in suffixes and not skip & set(p.relative_to(ROOT).parts)
    )


def imports_of(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module.split(".")[0])
    return names


def runner_imports() -> list[str]:
    bad = []
    for path in files_under("trial", {".py"}, SKIP - {"tests"}):
        for name in sorted(imports_of(path)):
            if OURS.match(name) and name not in ("wardsim_contracts", "wardsim_trial"):
                bad.append(f"{path.relative_to(ROOT)}: imports {name}")
    return bad


def who_names_the_runner() -> list[str]:
    found = []
    for folder in (*SIMULATOR, "judge", "calibrator"):
        for path in files_under(folder, CODE | DATA, SKIP - {"tests"}):
            text = path.read_text(encoding="utf-8", errors="ignore")
            found.extend(
                f"{path.relative_to(ROOT)}: {m.group(0)}" for m in NAMES_THE_RUNNER.finditer(text)
            )
    return found


def who_knows_the_system(folders: tuple[str, ...] = KNOWS_NOTHING) -> list[str]:
    found = []
    for folder in folders:
        for path in files_under(folder, CODE | DATA):
            text = path.read_text(encoding="utf-8", errors="ignore")
            found.extend(
                f"{path.relative_to(ROOT)}: {m.group(0)}" for m in ABOUT_THE_SYSTEM.finditer(text)
            )
    return found


def test_rule_1_the_runner_imports_only_the_contracts() -> None:
    assert runner_imports() == []


def test_rule_1_nothing_names_or_imports_the_runner() -> None:
    assert who_names_the_runner() == []


def test_rule_2_nothing_knows_what_the_system_is_made_of() -> None:
    assert who_knows_the_system() == []


@pytest.mark.parametrize(
    "broken",
    [
        "tokens_used = response.usage\n",
        "MODEL_NAME = 'big'\n",
        "number_of_agents: 12\n",
        "cost_per_token = 0.1\n",
        "an LLM decides\n",
    ],
)
def test_rule_2_fails_when_broken(broken: str) -> None:
    assert ABOUT_THE_SYSTEM.search(broken) is not None


@pytest.mark.parametrize(
    "broken", ["import wardsim_trial\n", "path = 'trial/examples'\n", "wardsim-trial run x\n"]
)
def test_rule_1_fails_when_broken(broken: str) -> None:
    assert NAMES_THE_RUNNER.search(broken) is not None


def test_rule_1_import_scan_fails_when_broken(tmp_path: Path) -> None:
    bad = tmp_path / "bad.py"
    bad.write_text("from wardsim_world import x\n")
    assert "wardsim_world" in imports_of(bad)
