# Developer / Operator Bootstrap

## Prerequisites

- Docker + Docker Compose
- Python 3.12+ (for local non-container runs)

## Initial setup

```bash
cp supervisor/.env.example supervisor/.env
cp node-agent/.env.example node-agent/.env
```

## Bring up local stack

```bash
make dev-up
```

Local ports:

- Supervisor API: `8000`
- Node Agent API: `8100`
- Postgres: `5432`

## Run migrations

```bash
make migrate-supervisor
```

## Run tests

```bash
make test-supervisor
make test-node-agent
```

## Health checks

```bash
curl http://localhost:8000/api/v1/healthz
curl http://localhost:8100/api/v1/healthz
```

## Notes

- Mutation endpoints are internal and token-protected.
- NAS remains a contract target (`nas://...`) in current implementation.
- DR routing switch remains metadata-only.
