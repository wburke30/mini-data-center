# Architecture v1.1

Supervisor: Ubuntu Server
Web Nodes: Raspberry Pi 5 (Pi OS Trixie)
Storage: NVMe / M.2 only (no SD cards)

Runtime stack:
Apache (Event MPM)
PHP‑FPM
MariaDB

Containers:
Docker + Docker Compose

Pilot topology:

Internet
  |
Cloudflare DNS
  |
Supervisor (HAProxy)
  |
Web Nodes
  |
NAS Backups

Supervisor Responsibilities:
- Admin panel
- Node orchestration
- Monitoring aggregation
- SSL tracking
- DNS automation
- Backup verification

Web Node Responsibilities:
- Apache runtime
- PHP runtime
- MariaDB database
- Website files
- Node agent
- Local backups