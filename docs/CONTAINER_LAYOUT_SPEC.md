# Container Layout Specification

Node Containers:
- Apache
- PHP-FPM
- MariaDB
- phpMyAdmin
- Node Agent

Supervisor Containers:
- Admin panel backend
- Admin panel frontend
- PostgreSQL metadata DB
- Monitoring stack

Container Policies:
- Restart unless-stopped
- Health checks required
- Logs forwarded to supervisor monitoring system