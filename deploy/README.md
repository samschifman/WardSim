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

Helm chart — **DEVELOPMENT_PLAN Phase 11** (not yet implemented).
