# Mini Datacenter Platform — Project Overview

## Purpose

The Mini Datacenter Platform is a privately operated hosting infrastructure designed to function like a small, self‑controlled datacenter. 
The goal is to provide reliable web hosting, centralized orchestration, strong data protection, and the ability to replace hardware without 
shutting down the platform.

Unlike traditional shared hosting, this system is designed so that the operator has full control over all hardware, software, and operational policies.

## Primary Objectives

The platform is designed to achieve the following goals:

• Near‑zero downtime operation  
• Modular infrastructure where hardware can be replaced without taking the system offline  
• Centralized orchestration and monitoring  
• Internal‑only administration (never exposed publicly)  
• Strong backup discipline with verified restore capability  
• Automated SSL certificate lifecycle management  
• Clear operational documentation to prevent architecture drift  

## System Architecture

The infrastructure is divided into three main planes:

### Control Plane

Runs on the **Supervisor server**.

Responsibilities:

• Admin dashboard  
• Cluster orchestration  
• Node health monitoring  
• SSL lifecycle tracking  
• DNS automation (Cloudflare API)  
• Backup verification  
• Restore testing coordination  
• Alerting and incident notifications  

Supervisor failure must **NOT interrupt hosted websites**.  
Web nodes continue operating independently.

### Data Plane

Runs on **Raspberry Pi web nodes**.

Each node hosts:

• Apache (Event MPM)  
• PHP‑FPM  
• MariaDB  
• Website files  
• phpMyAdmin (internal only)  
• Node agent container  

Each website stores its **files and database on the same node**.  
This reduces latency and removes cross‑node database dependencies.

Small service sites may share a node.  
Large or high‑traffic sites may receive dedicated nodes.

### Edge Plane

Handles DNS and internet entry.

The platform uses **Cloudflare DNS** which provides:

• Global DNS redundancy  
• DDoS protection  
• Easy infrastructure migration  
• API‑driven DNS automation  

## Traffic Flow

Internet
→ Cloudflare DNS
→ HAProxy Load Balancer (pilot runs on Supervisor)
→ Web Nodes
→ NAS Backup Storage

## Backup Strategy

Backups are stored on a **separate NAS system**.

Retention policy:

• Daily snapshots  
• Weekly snapshots  
• Monthly snapshots  

Supervisor verifies:

• Backup job completion  
• Backup presence on NAS  
• Data integrity  
• Weekly restore tests  

Backups are only considered valid when restore testing succeeds.

## Monitoring and Alerting

The supervisor monitors:

• Node health
• CPU / memory / disk usage
• Node temperature
• Container health
• SSL certificate expiration
• Backup status
• Network connectivity
• Security anomalies

Alerts are delivered through:

• Email
• SMS
• (Future) mobile app push notifications

## Security Model

Admin access is **never public**.

Access allowed only through:

• Office network
• VPN connection

Authentication includes:

• Administrator accounts
• Strong passwords
• Two‑factor authentication (TOTP)

phpMyAdmin is restricted to internal access only.

## Hardware Strategy

Supervisor:

• Ubuntu Server
• NVMe storage
• 16GB RAM recommended

Web Nodes:

• Raspberry Pi 5
• 8GB RAM standard
• 16GB for heavy workloads
• NVMe / M.2 storage only
• **No SD cards used in production**

## Operational Philosophy

This system is designed around a key datacenter principle:

**Infrastructure components must be replaceable without shutting down the platform.**

Web nodes should be treated as disposable compute units.  
If a node fails, workloads can be restored to another node using backups.

## Pilot Cluster

The first cluster will host:

• 3–5 small service websites

This pilot cluster validates:

• Deployment workflows
• SSL automation
• Backup integrity
• Restore testing
• Monitoring alerts
• Node replacement procedures

## Long‑Term Vision

Future expansions may include:

• Automated WordPress installers
• Multi‑cluster management
• Dedicated load balancer nodes
• Mobile monitoring application
• More advanced orchestration logic

The architecture is intentionally designed to grow without requiring a complete redesign.