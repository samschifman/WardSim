<!-- SPDX-License-Identifier: Apache-2.0 -->
# Deployment

Deployment manifests for WardSim. Ports, service-discovery names, startup order,
and health endpoints are pinned in
[ARCHITECTURE §16.3/§16.4](../docs/ARCHITECTURE.md).

## `compose/` — Single-host (Podman / Docker)

### Phase 1: EHR stack only

Currently stands up **PostgreSQL** and **HAPI FHIR** (R4). The full six-service
compose file is a Phase 10 deliverable.

| Service | Image | Port | Health |
|---------|-------|------|--------|
| `postgres` | `postgres:16-alpine` | 5432 | `pg_isready` |
| `hapi-fhir` | `hapiproject/hapi:v7.4.0` | 8080 | `GET /fhir/metadata` |

```bash
# Start
make compose-up
# or: podman compose -f deploy/compose/compose.yaml up -d

# Verify HAPI is healthy (may take 30-60s on first start)
curl -s http://localhost:8080/fhir/metadata | head

# Run integration tests
make test-integration

# Stop
make compose-down
```

Data persists across restarts via the `pgdata` named volume. To fully reset:

```bash
podman compose -f deploy/compose/compose.yaml down -v
```

## `helm/wardsim/` — OpenShift / Kubernetes

Helm chart — **DEVELOPMENT_PLAN Phase 11** (not yet implemented).
