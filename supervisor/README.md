# Supervisor Service

Supervisor is the **control plane** for Mini Data Center.

It owns:
- metadata models and persistence
- orchestration workflows (provisioning, backup, migration, disaster recovery)
- monitoring ingestion and alert/incident lifecycle
- internal machine-to-machine API boundaries

It does **not** execute compute-plane actions directly; node-local work is delegated to Node Agent.

## Major API groups

- `GET /api/v1/healthz`
- `/api/v1/nodes` (metadata)
- `/api/v1/accounts` (metadata)
- `/api/v1/deployment-jobs` (provisioning orchestration)
- `/api/v1/backups` (backup orchestration + verification)
- `/api/v1/migration-jobs` (site migration orchestration)
- `/api/v1/disaster-recovery-jobs` (DR orchestration + runbook scenarios)
- `/api/v1/monitoring` + `/api/v1/node-metrics` (ingestion/history)
- `/api/v1/alerts` + `/api/v1/incidents` (alert lifecycle)
- `/api/v1/audit-logs` (audit records)

## Authentication expectations

Internal machine auth is scope-separated:

- `X-Internal-Api-Token`: internal mutation endpoints
- `X-Node-Monitoring-Token`: monitoring ingestion

Supervisor->Node token is configured separately (`SUPERVISOR_TO_NODE_TOKEN`) and used by orchestration services.

## Configuration

Use `.env.example` as source of truth.

### Required security-sensitive values
- `SUPERVISOR_TO_NODE_TOKEN`
- `NODE_TO_SUPERVISOR_MONITORING_TOKEN`
- `INTERNAL_API_TOKEN`

### Optional rotation values
- `SUPERVISOR_TO_NODE_NEXT_TOKEN`
- `NODE_TO_SUPERVISOR_MONITORING_NEXT_TOKEN`
- `INTERNAL_API_NEXT_TOKEN`

### Optional network safeguard
- `TRUSTED_PROXY_CIDRS`

### Non-secret operational values
- `DATABASE_URL`
- `NAS_PATH_PREFIX`
- monitoring thresholds / heartbeat timeout

## Local development

```bash
cd supervisor
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

## Tests

```bash
cd supervisor
pytest -q
```

## Phase limitations

- DNS and SSL execution remain placeholders (metadata-oriented)
- NAS write automation is not yet real (path contract + metadata)
- DR routing switch is metadata-only (no real traffic cutover)
- No external notification integrations
