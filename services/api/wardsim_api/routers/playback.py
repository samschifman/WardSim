# SPDX-License-Identifier: Apache-2.0
"""Playback (H46; ``VIEWER_DESIGN.md`` §7.3): a finished run's view index, served as files.

Read-only, from the run bundles on a read-only mount (``WARDSIM_RUNS_DIR``); the engine is not
asked, so a bundle copied to another machine can be watched with this service alone. Part of the
observer face: **an agent identity is refused on every endpoint here**, as on the rest of it.

- ``GET /api/observer/playback`` — the runs with a view index, newest first, each with when it
  was made, how long it is and how it ended (0.10.1).
- ``GET /api/observer/runs/{run}/view/{path}`` — one file of a run's ``view/``: ``index.json``,
  ``catalogue.json``, ``series.json``, ``keys/<h>.json``, ``chunks/<h>.json``,
  ``record/<h>.json``, or a lookup shard such as ``subjects/3f.json``.

Every file is sent ``private, no-cache`` with an ``ETag`` (A5): a browser keeps it and asks again
cheaply, getting ``304`` while it is unchanged; no shared cache keeps the truth for anyone else,
and an index built again is never mistaken for the one before. A path that leads out of the run's
``view/`` — a link — is refused.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response

from ..identity import ObserverDep

router = APIRouter(prefix="/api/observer", tags=["observer"])

_RUN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._\-]{0,127}$")
_FILE = re.compile(
    r"^(index|catalogue|series|layout|measures|disruptions)\.json$"
    r"|^(keys|chunks|record)/\d{1,6}\.json$"
    r"|^(subjects|people|devices|units)/[0-9a-f]{2}\.json$"
)
CACHE = "private, no-cache"


def runs_dir() -> Path:
    return Path(os.environ.get("WARDSIM_RUNS_DIR", "working/runs"))


def _bundle(run: str) -> Path:
    if not _RUN.match(run):
        raise HTTPException(status_code=404, detail="no such run")
    bundle = runs_dir() / run
    if not (bundle / "manifest.json").is_file():
        raise HTTPException(status_code=404, detail="no such run")
    return bundle


def _finished(bundle: Path) -> bool:
    """A run is finished for the viewer once its finished index is in place (R1-10): the build
    copies the run's measures into it last, after every key and hour."""
    return (bundle / "view" / "measures.json").is_file()


def _preparing(bundle: Path) -> bool:
    """The run has ended (its measures are written) but its finished index is still being built."""
    return (bundle / "measures.json").is_file() and not _finished(bundle)


def _about(bundle: Path) -> dict[str, Any]:
    """When a run was made, how far it went and how it ended, from what its bundle already holds
    (0.10.1, U3): ``made`` is when its manifest was written (UTC); ``lengthSeconds`` the simulated
    span its view index covers, from the end of any warm-up; ``ended`` is ``completed`` or
    ``stopped`` once the run is sealed (its identity says which), and ``null`` while it is not."""
    from datetime import UTC, datetime

    made = datetime.fromtimestamp((bundle / "manifest.json").stat().st_mtime, tz=UTC)
    length: float | None = None
    try:
        span = json.loads((bundle / "view" / "index.json").read_text()).get("span") or {}
        length = float(span["simEnd"]) - float(span.get("simStart") or 0.0)
    except (ValueError, KeyError, TypeError):
        length = None
    ended: str | None = None
    try:
        identity = json.loads((bundle / "identity.json").read_text())
        if identity.get("simulationDigest") is not None:
            ended = "completed" if identity.get("completed") else "stopped"
    except (OSError, ValueError):
        ended = None
    return {
        "made": made.isoformat().replace("+00:00", "Z"),
        "lengthSeconds": length,
        "ended": ended,
    }


@router.get("/playback")
async def playback(caller: ObserverDep) -> JSONResponse:
    """The runs whose bundles have a view index, newest first."""
    found: list[dict[str, Any]] = []
    root = runs_dir()
    if root.is_dir():
        for manifest in root.glob("*/manifest.json"):
            bundle = manifest.parent
            if not (bundle / "view" / "index.json").is_file():
                continue
            try:
                provenance = json.loads(manifest.read_text())
            except ValueError:
                continue
            found.append(
                {
                    "runId": bundle.name,
                    "run": (provenance.get("manifest") or {}).get("run"),
                    # A decimal string: exact in a browser (U21).
                    "seed": None if provenance.get("seed") is None else str(provenance["seed"]),
                    "finished": _finished(bundle),
                    "preparing": _preparing(bundle),
                    "view": f"/api/observer/runs/{bundle.name}/view/index.json",
                    **_about(bundle),
                }
            )
    found.sort(key=lambda r: (str(r["made"]), str(r["runId"])), reverse=True)
    return JSONResponse(content={"status": "ok", "runs": found})


@router.get("/runs/{run}/view/{path:path}", response_model=None)
async def view_file(run: str, path: str, request: Request, caller: ObserverDep) -> Response:
    """One file of a run's view index, as it is on disk."""
    if not _FILE.match(path):
        raise HTTPException(status_code=404, detail="no such file in a view index")
    bundle = _bundle(run)
    target = bundle / "view" / path
    if not target.is_file() or not target.resolve().is_relative_to((bundle / "view").resolve()):
        raise HTTPException(status_code=404, detail="no such file in this run's view index")
    stat = target.stat()
    etag = f'"{stat.st_size:x}-{stat.st_mtime_ns:x}"'
    cache = CACHE
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers={"ETag": etag, "Cache-Control": cache})
    return FileResponse(
        target,
        media_type="application/json",
        headers={"ETag": etag, "Cache-Control": cache},
    )


#: What a judge reads of a bundle (part 3's bundle contract): packed for an outsider on another
#: machine (part 4, H75).
_PACKED = ("identity.json", "opening.ndjson", "log.ndjson", "manifest.json")


@router.get("/runs/{run}/bundle", response_model=None)
async def bundle_download(run: str, caller: ObserverDep) -> Response:
    """A finished run's bundle, as a judge reads it: its identity, its opening and its log,
    packed as ``tar.gz`` (part 4, H75). For a trial runner whose stack is elsewhere. Refused
    until the run is sealed (its identity has a simulation digest)."""
    import asyncio
    import tarfile
    import tempfile

    from starlette.background import BackgroundTask

    bundle = _bundle(run)
    identity_path = bundle / "identity.json"
    if not identity_path.is_file():
        raise HTTPException(status_code=404, detail="this run has no identity: convert it first")
    identity = json.loads(identity_path.read_text())
    if identity.get("simulationDigest") is None:
        raise HTTPException(status_code=409, detail="the run is not sealed yet")

    def pack() -> str:
        handle = tempfile.NamedTemporaryFile(suffix=".tar.gz", delete=False)
        with handle, tarfile.open(fileobj=handle, mode="w:gz") as tar:
            for name in _PACKED:
                if (bundle / name).is_file():
                    tar.add(bundle / name, arcname=f"{run}/{name}")
        return handle.name

    path = await asyncio.to_thread(pack)
    return FileResponse(
        path,
        media_type="application/gzip",
        filename=f"{run}.tar.gz",
        background=BackgroundTask(os.unlink, path),
    )
