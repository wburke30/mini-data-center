# Mini Data Center Platform (Phase 10 Readiness)

Mini Data Center is a split-plane hosting platform:

- **Supervisor** = control plane (metadata, orchestration, workflows)
- **Node Agent** = compute-plane execution surface (node-local actions)
- **NAS** = backup destination contract (not Supervisor storage)

This repository currently contains the backend services for phased delivery through:

- Phase 1-4: Supervisor metadata + provisioning orchestration
- Phase 5: backup orchestration + metadata verification
- Phase 6: monitoring ingestion + alert lifecycle
- Phase 7: migration orchestration
- Phase 8: service-to-service security hardening
- Phase 9: disaster recovery orchestration + runbook metadata
- Phase 10: repository cleanup + runnability + operational readiness docs

## Repository structure

```text
.
├── supervisor/   # Control-plane API + DB models + Alembic + tests
├── node-agent/   # Compute-plane API + mock-safe executor + tests
└── docs/         # Architecture, operations and phase guides
```

## Local development quickstart

### 1) Create env files

```bash
cp supervisor/.env.example supervisor/.env
cp node-agent/.env.example node-agent/.env
```

### 2) Start dev stack

```bash
docker compose -f docker-compose.dev.yml up --build
```

Services:

- Supervisor: `http://localhost:8000/api/v1/healthz`
- Node Agent: `http://localhost:8100/api/v1/healthz`
- Postgres: `localhost:5432`

### 3) Run migrations

```bash
make migrate-supervisor
```

### 4) Run tests

```bash
make test-supervisor
make test-node-agent
```

## Current limitations (still mocked / not yet real)

- No real DNS cutover or Cloudflare execution
- No real SSL issuance/renewal execution
- No real NAS transfer automation (NAS path is a contract and metadata target)
- No external notifications (email/SMS/PagerDuty/Slack)
- No full operator UI
- Disaster recovery includes executable metadata workflows but not full infra self-healing

## Additional docs

- `docs/IMPLEMENTATION_MASTER_PLAN.md` (authoritative phase guide)
- `docs/OPERATIONS.md`
- `docs/PRODUCTION_READINESS_CHECKLIST.md`
- `RELEASE_STATUS.md`
