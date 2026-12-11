# SPDX-License-Identifier: Apache-2.0
"""The Helm chart, rendered (A16, A20): the engine and the API share the run bundles' claim, the
API is scheduled beside the engine when the claim mounts on one node, the chart refuses to
render without the claim, and the broker takes any connection (Q16). Needs ``helm``; skipped
without it."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

CHART = Path(__file__).resolve().parents[3] / "deploy" / "helm" / "wardsim"
pytestmark = pytest.mark.skipif(shutil.which("helm") is None, reason="helm is not installed")


def render(*sets: str) -> list[dict[str, Any]]:
    args = ["helm", "template", "t", str(CHART)]
    for s in sets:
        args += ["--set", s]
    out = subprocess.run(args, capture_output=True, text=True, check=True).stdout
    return [d for d in yaml.safe_load_all(out) if d]


def deployment(docs: list[dict[str, Any]], name: str) -> dict[str, Any]:
    return next(d for d in docs if d["kind"] == "Deployment" and d["metadata"]["name"] == name)


def claims(spec: dict[str, Any]) -> set[str]:
    return {
        v["persistentVolumeClaim"]["claimName"]
        for v in spec["template"]["spec"].get("volumes", [])
        if "persistentVolumeClaim" in v
    }


def test_a20_the_engine_and_the_api_share_one_claim_and_sit_together_on_one_node() -> None:
    docs = render()
    engine, api = deployment(docs, "t-wardsim-sim-engine"), deployment(docs, "t-wardsim-api")
    assert "t-wardsim-working" in claims(engine["spec"]) & claims(api["spec"])
    affinity = api["spec"]["template"]["spec"]["affinity"]["podAffinity"]
    term = affinity["requiredDuringSchedulingIgnoredDuringExecution"][0]
    assert term["labelSelector"]["matchLabels"]["app.kubernetes.io/component"] == "sim-engine"
    many = deployment(render("working.persistence.accessMode=ReadWriteMany"), "t-wardsim-api")
    assert "affinity" not in many["spec"]["template"]["spec"]


def test_a20_the_chart_refuses_to_render_without_the_claim() -> None:
    with pytest.raises(subprocess.CalledProcessError) as refused:
        render("working.persistence.enabled=false")
    assert "working.persistence.enabled must be true" in refused.value.stderr


def test_q16_the_broker_takes_any_connection_and_the_services_bring_no_login() -> None:
    docs = render()
    nats = deployment(docs, "t-wardsim-nats")["spec"]["template"]["spec"]["containers"][0]
    assert "-c" not in nats["args"] and "--jetstream" in nats["args"]
    assert not [d for d in docs if d["metadata"]["name"].startswith("t-wardsim-nats-auth")]
    for name in ("t-wardsim-sim-engine", "t-wardsim-api"):
        container = deployment(docs, name)["spec"]["template"]["spec"]["containers"][0]
        assert not {e["name"] for e in container["env"]} & {
            "WARDSIM_NATS_USER",
            "WARDSIM_NATS_PASSWORD",
        }
