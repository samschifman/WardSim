<!-- SPDX-License-Identifier: Apache-2.0 -->
# Deployment

Deployment manifests for WardSim. Ports, service-discovery names, startup order,
and health endpoints are pinned in
[ARCHITECTURE §16.3/§16.4](../docs/ARCHITECTURE.md).

## `compose/` — Single-host (Podman / Docker)

The compose file stands up the full six-service stack:

| Service | Image / Build | Host Port | Health |
|---------|---------------|-----------|--------|
| `postgres` | `postgres:16-alpine` | 5432 | `pg_isready` |
| `hapi-fhir` | `hapiproject/hapi:v7.4.0` | 8080 | `GET /fhir/metadata` |
| `nats` | `nats:2.10-alpine` | 4222, 8222 | `GET :8222/healthz` |
| `sim-engine` | built from `services/sim-engine/Containerfile` | — (internal) | `GET :8081/healthz` |
| `api` | built from `services/api/Containerfile` | 8000 | `GET :8000/healthz` |
| `ui` | built from `ui/Containerfile` | 8088 | nginx (instant) |

### Quick start

```bash
# Build images and start all services
make compose-build && make compose-up
# or: podman compose -f deploy/compose/compose.yaml build
#     podman compose -f deploy/compose/compose.yaml up -d

# Wait ~60s for HAPI FHIR to initialise, then open the UI
open http://localhost:8088
```

### The broker's logins

NATS requires a login (`deploy/helm/wardsim/files/nats.conf`). The engine and the API connect as
`engine` and `api`; agents that follow the event stream on NATS directly connect as `agent`, which
may read `wardsim.event.>` and the JetStream stream `WARDSIM_EVENTS` and nothing else, with the
inbox prefix `_INBOX_agent`. The compose file's passwords default to `engine-local`, `api-local`
and `agent-local`, for a machine of your own; set `WARDSIM_NATS_ENGINE_PASSWORD`,
`WARDSIM_NATS_API_PASSWORD` and `WARDSIM_NATS_AGENT_PASSWORD` for anything else. The Helm chart
makes them once, in the Secret `<release>-wardsim-nats-auth`, unless `nats.auth.*` gives them.

### Verify

```bash
# API health
curl -s http://localhost:8000/healthz

# HAPI FHIR metadata
curl -s http://localhost:8080/fhir/metadata | head

# Run integration tests
make test-integration

# Run smoke test
bash deploy/compose/smoke-test.sh
```

### Reset

**Soft reset** — clears sim state (run, clock, metrics) but keeps FHIR data:

```bash
curl -X POST http://localhost:8000/api/sim/reset
```

Or use the Reset button in the UI dashboard.

**Hard reset** — destroys all data (postgres volumes) and restarts fresh:

```bash
make compose-reset
# or: podman compose -f deploy/compose/compose.yaml down -v
#     podman compose -f deploy/compose/compose.yaml up -d
```

### Stop

```bash
make compose-down
```

Data persists across restarts via the `pgdata` named volume.

## `helm/wardsim/` — OpenShift / Kubernetes

Helm chart deploying all six services with health probes, PVC persistence, and
Ingress (or OpenShift Route).

### Prerequisites

- Helm 3+
- `kubectl` or `oc` with cluster access
- Application images pushed to a container registry

### Install

```bash
helm install wardsim deploy/helm/wardsim \
  --set simEngine.image.repository=registry.example.com/wardsim-sim-engine \
  --set api.image.repository=registry.example.com/wardsim-api \
  --set ui.image.repository=registry.example.com/wardsim-ui \
  --set ingress.host=wardsim.example.com
```

For OpenShift Routes instead of Ingress:

```bash
helm install wardsim deploy/helm/wardsim \
  --set ingress.enabled=false \
  --set route.enabled=true \
  --set route.host=wardsim.apps.example.com \
  ...
```

### Cluster services

| Service | ClusterIP Port | Health |
|---------|----------------|--------|
| `postgres` | 5432 | `pg_isready` |
| `hapi-fhir` | 8080 | `GET /fhir/metadata` |
| `nats` | 4222, 8222 | `GET :8222/healthz` (a login is required: Secret `<release>-wardsim-nats-auth`) |
| `sim-engine` | 8081 | `GET /healthz`, `GET /readyz` |
| `api` | 8000 | `GET /healthz`, `GET /readyz` |
| `ui` | 8080 | `GET /` |

### Reset

**Soft reset** (no elevated privileges):

```bash
curl -X POST http://<ingress-host>/api/sim/reset
```

**Hard reset** (destroys all data):

```bash
helm uninstall wardsim
kubectl delete pvc -l app.kubernetes.io/instance=wardsim
helm install wardsim deploy/helm/wardsim [--set ...]
```

### Persistence / recovery verification

**A run does not survive the engine pod.** If the sim-engine pod is killed mid-run the run is
lost; what it had written — its run bundle, up to that moment, and any snapshots — is on the
working volume if `working.persistence.enabled` is set. The run list in the `wardsim` database
shows it as it was last recorded. To continue from a known state, start a new run from a
snapshot.

```bash
kubectl delete pod -l app.kubernetes.io/component=sim-engine
```

```bash
kubectl logs -l app.kubernetes.io/component=sim-engine -f
```

### Lint

```bash
make helm-lint
```
