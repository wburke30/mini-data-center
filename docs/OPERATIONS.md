# Operations (Current Implementation State)

This document describes what is operationally available **now** in code.

## Implemented operational surfaces

- Supervisor control-plane API
- Node Agent compute-plane API
- Metadata DB migrations (Alembic)
- Provisioning, backup, migration, and DR orchestration metadata workflows
- Monitoring ingestion and alert/incident metadata lifecycle
- Security hardening for machine-to-machine auth scopes

## Monitoring currently tracked

- CPU
- Memory
- Disk
- Temperature (optional)
- Node health / heartbeat
- Backup metadata status
- Restore-test placeholder status

## Important current limitations

- External notifications (email/SMS/PagerDuty/etc.) are **not implemented yet**
- DNS and SSL provider execution remain placeholders
- NAS transfer execution remains contractual/metadata-oriented
- DR routing switch is metadata-only

## Operator expectations

- Keep token scopes separated and rotated safely
- Verify backups before migration/DR restore
- Treat runbook-only DR scenarios as manual operator workflows
