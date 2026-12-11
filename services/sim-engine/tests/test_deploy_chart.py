# SPDX-License-Identifier: Apache-2.0
"""The Helm chart, rendered (A16, A20): the engine and the API share the run bundles' claim, the
API is scheduled beside the engine when the claim mounts on one node, the chart refuses to
render without the claim, and the broker requires a login. Needs ``helm``; skipped without it."""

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


def test_a16_the_broker_requires_a_login_and_the_services_have_theirs() -> None:
    docs = render()
    nats = deployment(docs, "t-wardsim-nats")["spec"]["template"]["spec"]["containers"][0]
    assert nats["args"] == ["-c", "/etc/nats/nats.conf"]
    config = next(d for d in docs if d["metadata"]["name"] == "t-wardsim-nats-config")
    assert "authorization" in config["data"]["nats.conf"]
    secret = next(d for d in docs if d["metadata"]["name"] == "t-wardsim-nats-auth")
    assert set(secret["data"]) == {"engine-password", "api-password", "agent-password"}
    for name, user in (("t-wardsim-sim-engine", "engine"), ("t-wardsim-api", "api")):
        env = {
            e["name"]: e
            for e in deployment(docs, name)["spec"]["template"]["spec"]["containers"][0]["env"]
        }
        assert env["WARDSIM_NATS_USER"]["value"] == user
        assert (
            env["WARDSIM_NATS_PASSWORD"]["valueFrom"]["secretKeyRef"]["key"] == f"{user}-password"
        )
