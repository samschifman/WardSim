<!-- SPDX-License-Identifier: Apache-2.0 -->
# Deployment

Deployment manifests for WardSim. **Scaffolding only in Phase 0** — the manifests are authored
later:

- `compose/` — single-host Podman/Docker (`compose.yaml`), **DEVELOPMENT_PLAN Phase 10**.
- `helm/wardsim/` — OpenShift/Kubernetes Helm chart (one Deployment per component, Services,
  Route/Ingress, PVCs, probes), **DEVELOPMENT_PLAN Phase 11**.

Ports, service-discovery names, startup order, and health endpoints are pinned in
[ARCHITECTURE §16.3/§16.4](../docs/ARCHITECTURE.md).
