# Cluster Network Design

Private cluster network example:

10.10.0.0/24

Supervisor:
10.10.0.10

Web nodes:
10.10.0.20
10.10.0.21
10.10.0.22

NAS backup server:
10.10.0.30

Firewall rules:

Supervisor:
Allow admin panel only from VPN / office LAN.

Web Nodes:
Allow HTTP/HTTPS from load balancer only.

NAS:
Allow backup transfers from nodes.