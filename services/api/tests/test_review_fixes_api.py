# SPDX-License-Identifier: Apache-2.0
"""Defects found by the reviews of part 2, at the API (CHANGES_NEEDED §9, §10)."""

from __future__ import annotations

import asyncio
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient


def test_a10_a16_nats_reconnects_for_ever_with_the_services_login_and_starts_again_if_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("WARDSIM_NATS_USER", "api")
    monkeypatch.setenv("WARDSIM_NATS_PASSWORD", "secret")
    with patch("wardsim_api.main.nats") as mock_nats:
        nc = AsyncMock()
        nc.is_connected = True
        mock_nats.connect = AsyncMock(return_value=nc)
        from wardsim_api.main import app

        with TestClient(app):
            kwargs: dict[str, Any] = mock_nats.connect.call_args.kwargs
            assert kwargs["max_reconnect_attempts"] == -1  # not two minutes and give up
            assert kwargs["user"] == "api" and kwargs["password"] == "secret"
            closed = kwargs["closed_cb"]
            asyncio.run(closed())
            assert app.state.nc is None and app.state.nats_retry is not None
            app.state.nats_retry.cancel()


def test_a12_the_request_header_is_exposed_to_a_browser() -> None:
    with patch("wardsim_api.main.nats") as mock_nats:
        mock_nats.connect = AsyncMock(side_effect=OSError("no bus"))
        from wardsim_api.main import app

        with TestClient(app) as client:
            got = client.options(
                "/api/health",
                headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"},
            )
            plain = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
            exposed = plain.headers.get("access-control-expose-headers", "")
            assert got.status_code in (200, 400) and "X-WardSim-Request" in exposed


def test_u21_a_seed_sent_as_digits_stays_exact() -> None:
    from wardsim_api.models import RunCreateRequest

    big = "9007199254740993"  # 2^53 + 1: a JavaScript number would make it ...992
    assert RunCreateRequest(manifest="m", seed=big).seed == 9007199254740993


def test_r1_10_a_run_is_finished_only_once_its_finished_index_is_in_place(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from wardsim_api.routers.playback import _finished, _preparing

    bundle = tmp_path / "run-x"
    (bundle / "view").mkdir(parents=True)
    (bundle / "view" / "index.json").write_text("{}")  # the live index
    assert not _finished(bundle) and not _preparing(bundle)
    (bundle / "measures.json").write_text("{}")  # ended; its index still being built
    assert not _finished(bundle) and _preparing(bundle)
    (bundle / "view" / "measures.json").write_text("{}")  # the build's last copy
    assert _finished(bundle) and not _preparing(bundle)
