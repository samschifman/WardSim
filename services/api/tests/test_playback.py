# SPDX-License-Identifier: Apache-2.0
"""Playback over the API (H46): with only the API and a directory of bundles, an observer lists
runs and fetches any file of a view index; an agent is refused on each."""

from __future__ import annotations

import json
import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

FIXTURE = (
    Path(__file__).resolve().parents[3]
    / "engine"
    / "wardsim_kernel"
    / "tests"
    / "fixtures"
    / "view-bundle"
)
JUDGE = {"Authorization": "Bearer judge-token"}
AGENT = {"Authorization": "Bearer agent-token"}


@pytest.fixture()
def api(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[tuple[TestClient, Path]]:
    runs = tmp_path / "runs"
    shutil.copytree(FIXTURE, runs / "run-fixture")
    identities = {
        "agent-token": {"id": "agent-7", "role": "agent"},
        "judge-token": {"id": "judge", "role": "observer"},
    }
    monkeypatch.setenv("WARDSIM_IDENTITIES", json.dumps(identities))
    monkeypatch.setenv("WARDSIM_RUNS_DIR", str(runs))
    with patch("wardsim_api.main.nats") as mock_nats:
        nc = AsyncMock()
        nc.is_connected = False
        mock_nats.connect = AsyncMock(side_effect=OSError("no NATS here"))
        from wardsim_api.main import app

        with TestClient(app) as client:
            yield client, runs / "run-fixture"


def every_file(bundle: Path) -> list[str]:
    return sorted(str(p.relative_to(bundle / "view")) for p in (bundle / "view").rglob("*.json"))


def test_an_observer_lists_runs_and_fetches_every_file_with_nothing_but_the_api(
    api: tuple[TestClient, Path],
) -> None:
    client, bundle = api
    listed = client.get("/api/observer/playback", headers=JUDGE)
    assert listed.status_code == 200
    (run,) = listed.json()["runs"]
    assert run["runId"] == "run-fixture" and run["finished"] is False
    for name in every_file(bundle):
        got = client.get(f"/api/observer/runs/run-fixture/view/{name}", headers=JUDGE)
        assert got.status_code == 200, name
        assert got.content == (bundle / "view" / name).read_bytes()
        assert got.headers["etag"] and got.headers["cache-control"] == "private, no-cache"


def test_a5_files_are_private_revalidate_by_etag_and_a_rebuilt_index_has_new_etags(
    api: tuple[TestClient, Path],
) -> None:
    client, bundle = api
    (bundle / "measures.json").write_text("{}")
    key = client.get("/api/observer/runs/run-fixture/view/keys/0.json", headers=JUDGE)
    # Never public and never immutable: no shared cache keeps the truth, nor an old index (A5).
    assert key.headers["cache-control"] == "private, no-cache"
    again = client.get(
        "/api/observer/runs/run-fixture/view/keys/0.json",
        headers={**JUDGE, "If-None-Match": key.headers["etag"]},
    )
    assert again.status_code == 304
    import os

    target = bundle / "view" / "keys" / "0.json"
    stat = target.stat()
    os.utime(target, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000))  # written again
    rebuilt = client.get(
        "/api/observer/runs/run-fixture/view/keys/0.json",
        headers={**JUDGE, "If-None-Match": key.headers["etag"]},
    )
    assert rebuilt.status_code == 200 and rebuilt.headers["etag"] != key.headers["etag"]


def test_a12_a_link_out_of_the_view_folder_is_not_followed(api: tuple[TestClient, Path]) -> None:
    client, bundle = api
    secret = bundle.parent / "outside.json"
    secret.write_text('{"truth": "elsewhere"}')
    link = bundle / "view" / "keys" / "999.json"
    link.symlink_to(secret)
    got = client.get("/api/observer/runs/run-fixture/view/keys/999.json", headers=JUDGE)
    assert got.status_code == 404


def test_an_agent_is_refused_on_every_playback_endpoint(api: tuple[TestClient, Path]) -> None:
    client, bundle = api
    paths = ["/api/observer/playback"] + [
        f"/api/observer/runs/run-fixture/view/{name}" for name in every_file(bundle)
    ]
    for path in paths:
        assert client.get(path, headers=AGENT).status_code == 403, path
        assert client.get(path).status_code == 401, path


@pytest.mark.parametrize(
    "path",
    [
        "../manifest.json",
        "keys/../../log.ndjson",
        "log.ndjson",
        "keys/x.json",
        "subjects/zz.json",
    ],
)
def test_nothing_outside_the_view_index_is_served(api: tuple[TestClient, Path], path: str) -> None:
    client, _ = api
    got: Any = client.get(f"/api/observer/runs/run-fixture/view/{path}", headers=JUDGE)
    assert got.status_code == 404
    assert client.get("/api/observer/runs/..%2F/view/index.json", headers=JUDGE).status_code == 404


def test_a_run_is_finished_only_once_its_finished_index_is_in_place(tmp_path: Path) -> None:
    """R1-10: an ended run whose index is still being built is preparing, not finished."""
    from wardsim_api.routers.playback import _finished, _preparing

    bundle = tmp_path / "run-x"
    (bundle / "view").mkdir(parents=True)
    (bundle / "view" / "index.json").write_text("{}")  # the live index
    assert not _finished(bundle) and not _preparing(bundle)
    (bundle / "measures.json").write_text("{}")  # ended; its index still being built
    assert not _finished(bundle) and _preparing(bundle)
    (bundle / "view" / "measures.json").write_text("{}")  # the build's last copy
    assert _finished(bundle) and not _preparing(bundle)


def test_the_run_list_says_when_a_run_was_made_how_long_it_is_and_how_it_ended(
    api: tuple[TestClient, Path],
) -> None:
    """The run list's Made, Length and Ended (0.10.1, U3), from what the bundle already holds."""
    client, bundle = api
    (run,) = client.get("/api/observer/playback", headers=JUDGE).json()["runs"]
    assert run["made"].endswith("Z")
    span = json.loads((bundle / "view" / "index.json").read_text())["span"]
    assert run["lengthSeconds"] == span["simEnd"] - (span.get("simStart") or 0.0)
    assert run["ended"] is None
    (bundle / "identity.json").write_text(json.dumps({"simulationDigest": "x", "completed": False}))
    (run,) = client.get("/api/observer/playback", headers=JUDGE).json()["runs"]
    assert run["ended"] == "stopped"
    (bundle / "identity.json").write_text(json.dumps({"simulationDigest": "x", "completed": True}))
    (run,) = client.get("/api/observer/playback", headers=JUDGE).json()["runs"]
    assert run["ended"] == "completed"
