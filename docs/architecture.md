# Architecture

This document goes one level deeper than the README: design principles, layers, and why things are
the way they are.

## Design principles

1. **One box, many small guests.** Proxmox VE on a single 6-core host with 16 GB RAM.
   Every service is its own unprivileged LXC container (or a VM when it needs its own kernel/OS).
   That keeps blast radius small, upgrades isolated, and makes backup/restore a per-guest operation.
2. **Zero budget for software.** Everything runs on free/open-source software and free tiers:
   Let's Encrypt for TLS, Cloudflare for DNS, Brevo for outbound SMTP relay, DuckDNS as a secondary
   dynamic-DNS. No paid subscriptions anywhere in the lab.
3. **Nothing exposed that does not have to be.** Internet-facing ports: 80/443 (reverse proxy),
   and WireGuard UDP. Management ports (SSH, Proxmox UI, databases)
   are LAN-only and admin access goes through a bastion (Warpgate) with audit.
4. **Pinned images, snapshot before change.** Container images are pinned by tag (`nextcloud:35-apache`,
   `mariadb:10`), and risky changes start with a Proxmox snapshot or a config backup.
5. **Backups are tested, not assumed.** Three pipelines (vzdump, restic, PVE-config) plus documented
   restore tests (restore to a scratch CT, sha256 compare, `zstd -t`).
6. **Secrets stay off git.** All docs reference paths on the hosts; nothing sensitive is committed.

## Layers

```
                 ┌────────────────────────────────────────────┐
   External      │ Internet → MikroTik → NPM → HTTPS services │
                 │ Cloudflare DNS · Brevo relay · Let's Encrypt│
                 └────────────────────────────────────────────┘
                                    │
                 ┌────────────────────────────────────────────┐
   Edge          │ Nginx Proxy Manager (CT 100)               │
                 │ 29 hosts · wildcard TLS · HSTS · HTTP/2    │
                 └────────────────────────────────────────────┘
                                    │
                 ┌────────────────────────────────────────────┐
   Identity      │ Authentik (CT 114) — OIDC provider          │
                 │ Nextcloud · Proxmox · invoice-tracker       │
                 └────────────────────────────────────────────┘
                                    │
                 ┌────────────────────────────────────────────┐
   Apps          │ Nextcloud · Home Assistant · Vaultwarden    │
                 │ Mailcow · invoice-tracker · Nametag · WYL   │
                 └────────────────────────────────────────────┘
                                    │
                 ┌────────────────────────────────────────────┐
   Platform      │ Proxmox VE 9 — 15 LXC + 2 VM           │
                 │ nvme-thin / sata-thin / local / NFS 4TB    │
                 └────────────────────────────────────────────┘
```

## Guest sizing

After a resource audit (Dec 2026) every container was right-sized: memory ceilings now sit
comfortably above real usage (typically 2–8× headroom), which prevents a single runaway process from
pushing the host into swap.

**VM 300 (win11)** was the single biggest consumer: it had a fixed 8 GB allocation and no balloon.
Now: `onboot: 0` (start on demand) and a **memory balloon**; the guest can be shrunk live with
`qm monitor 300 balloon 4096` (qemu RSS drops from ~8 GB to ~4 GB). A hard cap is a `memory` change.

## Boot & failure design

- Guests have `onboot: 1` except VM 300, VM 200 (pfsense, retired) and the two optional CTs (109/111).
- The 4 TB disk is owned by CT 112 (OMV, privileged) and exported over NFS (`backup-4tb`) and SMB.
  The PVE host does **not** mount the USB disk; if OMV is down, NFS mount is down but the host boots
  (no hard fstab dependency).
- PVE host config is backed up daily (incl. `/etc/pve` and `priv/`).

## What is *not* here (and why)

- **No cluster / HA** — single node. High availability is achieved with fast restores (documented) and backups.
- **No IPv6** — disabled on the router on purpose.
- **No Kubernetes** — 15 LXC containers on one host do not need an orchestrator.
- **No secrets manager** — Vaultwarden holds the personal credentials; server-side tokens live in `600` files.
