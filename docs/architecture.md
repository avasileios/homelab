# Architecture

This document goes one level deeper than the README: design principles, layers, and why things are
the way they are.

## Design principles

1. **One box, many small guests.** Proxmox VE on a single Intel i7-8700 with 16 GB RAM.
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

After a full resource audit (Dec 2026) every container was right-sized:

| Guest | Before (MB) | After (MB) | Real usage (cgroup) |
|---|---:|---:|---:|
| CT 101 Home Assistant | 6144 | 3072 | ~316 |
| CT 104 Hermes | 8192 | 4096 | ~900 |
| CT 105 Nextcloud | 8096 | 4096 | ~480 |
| CT 114 Authentik | 4096 | 2048 | ~315 |
| CT 112 OMV | 4096 | 1024 | ~157 |
| CT 100 NPM | 2048 | 1024 | ~190 |
| CT 102 Vaultwarden | 1024 | 512 | ~206 |
| CT 106 invoice-tracker | 1024 | 512 | ~96 |
| CT 107 Uptime Kuma | 1024 | 512 | ~195 |
| CT 108 Warpgate | 512 | 768 | ~190 |
| CT 201 debiantest | 4096 | 512 | ~42 |
| CT 103 Mailcow | 6144 | *unchanged* | ~2690 |
| CT 113 AdGuard | 1024 | *unchanged* | ~310 |

The total memory **ceiling** dropped from ~46 GB to ~15 GB. Containers only consume what they actually
touch, but the lowered ceilings prevent a runaway process from pushing the host into swap.

**VM 300 (win11)** was the single biggest consumer: 8192 MB with `balloon: 0`.
Now: `onboot: 0` (start on demand) and `balloon: 4096`; live shrink with
`qm monitor 300 balloon 4096` → qemu RSS 8075 → 4079 MB.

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
