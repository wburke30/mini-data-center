# Architecture Overview

Platform architecture consists of:

Supervisor (Control Plane)
Web Nodes (Data Plane)
Cloudflare DNS (Edge Plane)
NAS Backup Storage

Traffic flow:

Internet
 → Cloudflare DNS
 → HAProxy (Supervisor for pilot)
 → Web Nodes
 → NAS Backup

Supervisor coordinates but does not serve site traffic directly.