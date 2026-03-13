# Production Readiness Checklist (Phase 10)

This checklist is intentionally constrained to current implemented architecture and phase boundaries.

## 1. Configuration review

- [ ] `supervisor/.env` created from `.env.example`
- [ ] `node-agent/.env` created from `.env.example`
- [ ] Tokens are unique per scope:
  - [ ] `SUPERVISOR_TO_NODE_TOKEN`
  - [ ] `NODE_TO_SUPERVISOR_MONITORING_TOKEN`
  - [ ] `INTERNAL_API_TOKEN`
- [ ] Optional `*_NEXT_TOKEN` values set when performing rotation
- [ ] `TRUSTED_PROXY_CIDRS` / `TRUSTED_SUPERVISOR_CIDRS` reviewed for private-network enforcement

## 2. Database and migration review

- [ ] Postgres connectivity verified
- [ ] Alembic `upgrade head` executed successfully
- [ ] Migration history includes Phase 9 DR schema (`20261013_0006`)

## 3. Node registration and control-plane assumptions

- [ ] At least one node is registered and online
- [ ] Node `agent_base_url` reachable from Supervisor network
- [ ] Supervisor->Node token values match between services

## 4. Backup foundation checks

- [ ] `NAS_PATH_PREFIX` reviewed and aligned to intended NAS contract path
- [ ] Backup metadata includes checksum, storage_path, size
- [ ] Backup verification is `verified` before migration/DR restore execution

## 5. Monitoring and alerting review

- [ ] Monitoring token scope configured separately from internal mutation token
- [ ] CPU/memory/disk thresholds reviewed for environment
- [ ] Heartbeat timeout reviewed against node report cadence

## 6. Security checks

- [ ] Internal mutation endpoints protected by internal token
- [ ] Monitoring ingest protected by node-monitoring token
- [ ] Request-ID propagation validated through logs
- [ ] Secret redaction behavior verified in structured logs

## 7. Operational workflow checks

- [ ] Provisioning workflow can run end-to-end in dev
- [ ] Backup workflow can run and verify metadata
- [ ] Migration workflow can run and retry
- [ ] DR workflow can run executable scenario and runbook-only scenario

## 8. Known deferred items (not blockers for current phase)

- Real DNS cutover automation
- Real SSL issuance/renewal automation
- Real NAS transfer implementation
- External notification integrations
- Full disaster-recovery infrastructure self-healing
