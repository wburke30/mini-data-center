# Node Agent Service

Node Agent is the **compute-plane execution API** used by Supervisor.

It exposes authenticated action endpoints and currently uses a mock-safe executor for phased implementation.

## Major API groups

- `GET /api/v1/healthz`
- `/api/v1/actions/*`
  - deploy/remove site
  - create database
  - backup/restore site
  - issue/renew SSL placeholders
  - report health/metrics placeholders

## Authentication expectations

Node Agent accepts Supervisor machine auth via:

- Header: `X-Supervisor-Token`
- Token config: `SUPERVISOR_TO_NODE_TOKEN` (+ optional next token)

Optional source network guard:
- `TRUSTED_SUPERVISOR_CIDRS`

## Configuration

Use `.env.example`.

### Required security-sensitive values
- `SUPERVISOR_TO_NODE_TOKEN`

### Optional rotation
- `SUPERVISOR_TO_NODE_NEXT_TOKEN`

### Optional compatibility alias
- `SUPERVISOR_API_TOKEN`

### Non-secret values
- `NODE_ID`
- `NODE_NAME`
- `NAS_PATH_PREFIX`

## Local development

```bash
cd node-agent
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8100
```

## Tests

```bash
cd node-agent
pytest -q
```

## Phase limitations

- Executor is mock-safe for phased delivery
- No real provider-side DNS/SSL integrations
- Restore behavior is placeholder-compatible for orchestration testing
