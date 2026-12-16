<!-- SPDX-License-Identifier: Apache-2.0 -->
# Deployment

Deployment manifests for WardSim. This file is where the service names, ports, bring-up order
and health endpoints are written down; the compose file and the Helm chart are what enforce them.
The design is [`ARCHITECTURE.md`](../docs/full-hospital/ARCHITECTURE.md) §14.

### Bring-up order and health

Compose enforces the order with `depends_on` (`condition: service_healthy` except where noted),
Helm with readiness probes:

**`wardsim-postgres` → `wardsim-hapi-fhir` and `wardsim-nats` → `wardsim-sim-engine` →
`wardsim-api` → `wardsim-ui`.** The engine waits only for HAPI to have *started*
(`service_started`): HAPI's image has no shell, so it carries no health check, and compose gives
it a long start period instead.

- `wardsim-postgres`: `pg_isready`.
- `wardsim-hapi-fhir`: HTTP 200 on `/fhir/metadata`, checked from outside the container.
- `wardsim-nats`: HTTP 200 on `:8222/healthz`.
- `wardsim-sim-engine` (`:8081`) and `wardsim-api` (`:8000`): `/healthz` says the process is up;
  `/readyz` says whether it can work. The API is ready when NATS is connected and the FHIR server
  answers `/metadata`; the engine when NATS is connected and its run has not failed.

`wardsim-hapi-fhir` and `wardsim-ui` both listen on container port 8080, in separate containers;
compose publishes them on distinct host ports.

### Settings the API reads

| Variable | Default | What it is |
|---|---|---|
| `NATS_URL` | `nats://localhost:4222` | The broker |
| `FHIR_BASE_URL` | `http://localhost:8080/fhir` | The record |
| `CORS_ORIGIN` | `http://localhost:5173` (the Vite dev server) | The one origin the browser may call the API from: the viewer's. Compose sets it to the UI's host port |
| `WARDSIM_IDENTITIES` | unset | A JSON table of bearer token → identity (`operator`, `agent` or `observer`). With it and `WARDSIM_API_TOKEN` both unset the API is open and every caller is the operator, which is the development default (`ARCHITECTURE.md` §10.3; [`SECURITY.md`](../SECURITY.md)) |
| `WARDSIM_API_TOKEN` | unset | One operator token, the older form of the table |
| `WARDSIM_REQUIRE_IDENTITY` | unset | `1` on a stack a trial runs on: an empty table refuses every caller instead of opening |

## `compose/` — Single-host (Podman / Docker)

The compose file stands up the full six-service stack:

| Service | Image / Build | Host Port | Health |
|---------|---------------|-----------|--------|
| `wardsim-postgres` | `postgres:16-alpine` | 5432 | `pg_isready` |
| `wardsim-hapi-fhir` | `hapiproject/hapi:v7.4.0` | 8080 | `GET /fhir/metadata` |
| `wardsim-nats` | `nats:2.10-alpine` | 4222, 8222 | `GET :8222/healthz` |
| `wardsim-sim-engine` | built from `services/sim-engine/Containerfile` | — (internal) | `GET :8081/healthz` |
| `wardsim-api` | built from `services/api/Containerfile` | 8000 | `GET :8000/healthz` |
| `wardsim-ui` | built from `ui/Containerfile` | 8088 | nginx (instant) |

### Quick start

```bash
# Build images and start all services
make compose-build && make compose-up
# or: podman compose -f deploy/compose/compose.yaml build
#     podman compose -f deploy/compose/compose.yaml up -d

# Wait ~60s for HAPI FHIR to initialise, then open the UI
open http://localhost:8088
```

### The broker has no logins

NATS takes any connection (Sam, 11 December 2026, Q16): WardSim holds no protected data, and the
worst a stray client can do is spoil an experiment. Agents are expected to subscribe to
`wardsim.event.>` (or the JetStream stream `WARDSIM_EVENTS`) and nothing else; everything else on
the broker is the engine's own traffic, the truth included. Logins with subject permissions for
agents are a future enhancement (`docs/full-hospital/CHANGES_NEEDED.md` §11.4). The engine and the
API log in if `WARDSIM_NATS_USER` and `WARDSIM_NATS_PASSWORD` are set.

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

Or use the Reset button in the viewer's operator bar.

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

Names as installed with the release name `wardsim` (`<release>-<service>`).

| Service | ClusterIP Port | Health |
|---------|----------------|--------|
| `wardsim-postgres` | 5432 | `pg_isready` |
| `wardsim-hapi-fhir` | 8080 | `GET /fhir/metadata` |
| `wardsim-nats` | 4222, 8222 | `GET :8222/healthz` |
| `wardsim-sim-engine` | 8081 | `GET /healthz`, `GET /readyz` |
| `wardsim-api` | 8000 | `GET /healthz`, `GET /readyz` |
| `wardsim-ui` | 8080 | `GET /` |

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
