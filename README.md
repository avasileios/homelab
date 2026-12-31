# 🏠 Homelab — self-hosted infrastructure on Proxmox VE

> One box, **17 guests, 30+ services**, a real domain with real TLS, a self-hosted mail server,
> single sign-on, automated backups and a bastion with full session audit — built with free tiers
> and a lot of care.

![Proxmox VE](https://img.shields.io/badge/Proxmox%20VE-9-E57000?logo=proxmox&logoColor=white)
![Debian](https://img.shields.io/badge/Debian-12%20%2F%2013-A81D33?logo=debian&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-compose-2496ED?logo=docker&logoColor=white)
![Authentik](https://img.shields.io/badge/SSO-Authentik%20(OIDC)-fd4b2d)
![Mailcow](https://img.shields.io/badge/mail-Mailcow-2f7d32)
![License](https://img.shields.io/badge/license-MIT-green)

**Domain:** `vantonopoulos.gr` (Cloudflare DNS) · **Location:** Athens, Greece · **Budget:** 0 € for software

---

## TL;DR

| | |
|---|---|
| **Hypervisor** | Proxmox VE 9 — single node, 6-core CPU, 16 GB RAM |
| **Guests** | **15 LXC** containers + **2 VMs** (Windows 11 Pro test VM · pfSense retired, kept stopped) |
| **Reverse proxy** | Nginx Proxy Manager — **29 proxy hosts** behind a Let's Encrypt wildcard |
| **SSO** | Authentik (OIDC): Nextcloud, Proxmox, custom invoice-tracker |
| **Mail** | Self-hosted Mailcow (18 containers, 7 mailboxes) — SPF / DKIM / DMARC / TLS-RPT, Brevo relay |
| **DNS / ad-block** | AdGuard Home — DoH upstream, **≈1.4 M filter rules**, internal `.gr` rewrites |
| **Remote access** | WireGuard (`homelab-vpn`, 10.0.0.0/28) + **Warpgate** bastion (SSH, audit) + NPM HTTPS |
| **Backups** | weekly `vzdump` (zstd, 8 weekly + 3 monthly) · daily `restic` for Nextcloud · daily PVE config tar — all **restore-tested** |
| **Monitoring** | Uptime Kuma (11 monitors → Telegram) · weekly update/backup report · SMART guard on the 4 TB disk |

---

## Architecture

![Architecture overview](docs/diagrams/architecture.svg)

More diagrams:

| Diagram | What it shows |
|---|---|
| [Network & remote access](docs/diagrams/network-access.svg) | WAN → MikroTik NAT → NPM / WireGuard / Warpgate paths, internal DNS rewrites |
| [Mail flow](docs/diagrams/mail-flow.svg) | Mailcow 18 containers, inbound/outbound paths, Brevo relay, DNS records, 2FA app passwords |
| [Backup & recovery](docs/diagrams/backup-flow.svg) | vzdump / restic / PVE-config pipelines, retention, verification |
| [SSO flow](docs/diagrams/sso-flow.svg) | Authentik OIDC authorization-code flow, claims mapping, the three integrated apps |

> All diagrams are generated as hand-written SVG by [`tools/gen_diagrams.py`](tools/gen_diagrams.py) (stdlib only) —
> no external diagram service, editable and diff-able.

### The physical picture

```
Internet (PPPoE, dynamic IPv4)
    │  80/443 NAT → 192.168.1.201 (NPM)          UDP 51821 → WireGuard
    ▼
MikroTik router (RouterOS 7) — DHCP, NAT, DNS → 192.168.1.213, WG server
    │  vmbr0 192.168.1.0/24
    ▼
Proxmox VE 9 — 192.168.1.200 — 15 LXC + 2 VM
    ├── CT 100 Nginx Proxy Manager   .201  29 proxy hosts, wildcard TLS
    ├── CT 101 Home Assistant        .202  Home Assistant · Mosquitto · govee2mqtt · wyoming
    ├── CT 102 Vaultwarden           .203  SMTP invites · TFA app passwords
    ├── CT 103 debianmail            .204  Mailcow 18 containers · Brevo relay
    ├── CT 104 hermes                .207  AI ops agent · fail2ban · ufw
    ├── CT 105 nextcloud             .206  Nextcloud 35 · MariaDB · Redis · restic
    ├── CT 106 invoice-tracker       .209  Express + SQLite · OIDC SSO
    ├── CT 107 uptimekuma            .208  Uptime Kuma
    ├── CT 108 warpgate              .117  Bastion: SSH 2222 · UI 8888
    ├── CT 109 nametag               .215  Personal CRM (stopped by default)
    ├── CT 111 watchyourlan          .116  LAN scanner (stopped by default)
    ├── CT 112 omv                   .205  OpenMediaVault 7 · 4 TB USB (NFS/SMB, restic repo)
    ├── CT 113 dns                   .213  AdGuard Home
    ├── CT 114 authentik             .218  OIDC SSO provider
    ├── CT 201 debiantest            .199  Debian (idle)
    ├── VM 300 win11                 .210  Windows 11 Pro · memory balloon
    └── VM 200 pfsense               —     retired, kept stopped
```

---

## Screenshots

| Proxmox — Datacenter summary | Proxmox — node summary |
|---|---|
| ![Proxmox datacenter summary](docs/screenshots/proxmox-datacenter-summary.png) | ![Proxmox node summary](docs/screenshots/proxmox-node-summary.png) |

*(captured from the live instance with a temporary read-only auditor account)*

---

## Hardware & storage

A single 6-core x86 host with 16 GB RAM and three disks: an NVMe SSD (1 TB) for the guest disks,
a SATA SSD (1 TB) for secondary guests, and a **4 TB USB HDD** owned by OMV for backups.

| Storage | Type | Holds |
|---|---|---|
| `nvme-thin-1tb` | LVM-thin on NVMe SSD | all guest disks (except CT 111/112/VM 200) |
| `sata-thin-1tb` | LVM-thin on SATA SSD | CT 111, CT 112, VM 200 |
| `local` | dir (host root) | ISOs, templates, snippets |
| `backup-4tb` | **NFS** from CT 112 | vzdump dumps, PVE config archives, restic repo |

The 4 TB disk is **not** mounted by the host: CT 112 (OMV, privileged) owns it and exports it over NFS/SMB.
See [`docs/network.md`](docs/network.md) and [`configs/proxmox/ct-112.conf.example`](configs/proxmox/ct-112.conf.example).

---

## Guest inventory

| ID | Host | IP | Runs |
|---|---|---|---|
| 100 | nginxproxymanager | 192.168.1.201 | Nginx Proxy Manager (native), 29 hosts |
| 101 | ubuntuhomeassist | 192.168.1.202 | Home Assistant + Mosquitto + govee2mqtt |
| 102 | vaultwarden | 192.168.1.203 | Vaultwarden |
| 103 | debianmail | 192.168.1.204 | Mailcow (18 containers) |
| 104 | hermes | 192.168.1.207 | Hermes agent, tvview, fail2ban, ufw |
| 105 | nextcloud | 192.168.1.206 | Nextcloud 35 (Apache + MariaDB + Redis), static sites |
| 106 | invoice-tracker | 192.168.1.209 | Express + better-sqlite3 app (Node) |
| 107 | uptimekuma | 192.168.1.208 | Uptime Kuma → Telegram |
| 108 | warpgate | 192.168.1.117 | Warpgate bastion |
| 109 | nametag | 192.168.1.215 | Nametag CRM (stopped by default) |
| 111 | watchyourlan | 192.168.1.116 | WatchYourLAN (stopped by default) |
| 112 | omv | 192.168.1.205 | OpenMediaVault 7 (privileged, USB disk passthrough) |
| 113 | dns | 192.168.1.213 | AdGuard Home |
| 114 | authentik | 192.168.1.218 | Authentik (OIDC) |
| 201 | debiantest | 192.168.1.199 | Debian (idle) |
| VM 300 | win11 | 192.168.1.210 | Windows 11 Pro · noVNC console |

> All guests were **right-sized** after a resource audit: memory ceilings sit comfortably above real
> usage, and the Windows VM has an elastic memory balloon instead of a fixed allocation.

---

## Core services

### 🔀 Reverse proxy — Nginx Proxy Manager (CT 100)
- **29 active proxy hosts** on one Let's Encrypt **wildcard** `*.vantonopoulos.gr` (DNS-01).
- HTTP/2, HSTS, forced HTTPS, websocket support; `client_max_body_size 0` for Nextcloud.
- fail2ban jails: `sshd` + `npm-scanner`. Cert sync cron on CT 104 (wildcard → mailcow).
- Default site redirects unknown Host headers to the apex.

### 🔐 SSO — Authentik (CT 114)
![SSO flow](docs/diagrams/sso-flow.svg)

- **OIDC provider** `auth.vantonopoulos.gr` (Authentik, PostgreSQL, Python 3).
- Applications: **Nextcloud** (provider identifier `SSO`), **Proxmox VE** (OIDC realm), **invoice-tracker**.
- Flows: authentication (TOTP MFA available), recovery (email), user settings; SMTP via local mailcow.
- Not supported by Vaultwarden/HA/Warpgate/AdGuard/SOGo — kept on their own auth.

### 📧 Mail — Mailcow (CT 103)
- **18 containers** (postfix, dovecot, rspamd, sogo, nginx, clamd, mysql, redis, unbound, …).
- **7 mailboxes** — `vasilis@`, `info@`, `admin@`, `postmaster@`, `abuse@`, `misc@`, `no-reply@`.
- DNS: `MX mail.vantonopoulos.gr`, `SPF v=spf1 mx include:spf.brevo.com ~all`, DKIM (`dkim._domainkey`),
  `DMARC p=quarantine`, `TLS-RPT _smtp._tls`.
- **Outbound via Brevo relay** (dynamic WAN IP → no self-hosted reputation).
- Server-side copies of sent mail (`sender_bcc` → `+sent`), sieve rejects mail to `no-reply@`,
  SOGo identities + signatures, **TOTP 2FA** → IMAP/SMTP clients use **app passwords**.
- TLS: Let's Encrypt wildcard (same `*.vantonopoulos.gr`). Backups: weekly vzdump + restic
- See the [mail flow diagram](docs/diagrams/mail-flow.svg).

### 🔑 Vaultwarden (CT 102)
- **Vaultwarden**, `https://vault.vantonopoulos.gr`, `SIGNUPS_ALLOWED=false` — accounts by **invitation**.
- **SMTP** configured (mailcow, `no-reply@`) so invitations and emergency-access emails work.
- 3 accounts (owner + 2 invited friends); emergency access enabled (takeover w/ wait period).
- 2FA (TOTP) optional per account; mailbox TFA → **app passwords** for IMAP/SMTP.
- Admin panel protected by an argon2 hash of an admin token.

### ☁️ Nextcloud 35 (CT 105)
- `nextcloud:35-apache` + `mariadb:10` + `redis:alpine`, **pinned images**, docker compose in `/root/nextcloud-docker`.
- Tuning files mounted read-only: [`php-tuning.ini`](configs/nextcloud/php-tuning.ini),
  [`db-tuning.cnf`](configs/nextcloud/db-tuning.cnf), [`apache-tuning.conf`](configs/nextcloud/apache-tuning.conf).
- 2 GB uploads (`LimitRequestBody` 2147483648 + `PHP_UPLOAD_LIMIT=2G`), OPcache 256 MB, APCu 128 MB, JIT off.
- MariaDB: buffer pool 1 GB, `innodb_flush_log_at_trx_commit=1`, slow log 2 s.
- **restic** daily to the OMV 4 TB disk (different physical disk than the data!) + weekly vzdump (data excluded).
- user_oidc provider `SSO` → Authentik. Cron every 5 min, maintenance window 01:00–05:00 UTC.

### 🌐 DNS & ad-block — AdGuard Home (CT 113)
- DoH upstream (Cloudflare + Quad9, load-balanced), bootstrap 1.1.1.1 / 9.9.9.9.
- **≈1.4 M filter rules**: AdGuard DNS, OISD Big, HaGeZi NSFW, Phishing Army, HaGeZi Threat Intel.
- Rewrites: `*.vantonopoulos.gr → 192.168.1.201` (NPM), `mail.vantonopoulos.gr → 192.168.1.204`.
- >1 M filter rules need a generous memory limit (an OOM incident is documented in
  [`docs/lessons-learned.md`](docs/lessons-learned.md)).

### 🛡️ Remote access
| Path | How |
|---|---|
| **HTTPS** | Internet → MikroTik 443 → NPM → service (SSO redirect to Authentik when applicable) |
| **WireGuard** | `homelab-vpn` on MikroTik — UDP 51821, 10.0.0.0/28, peers .2/.3/.4, split tunnel |
| **SSH** | **Warpgate bastion** CT 108 (`192.168.1.117:2222`) — `user#target` routing to 15 CTs + PVE, Warpgate's own keys, **session audit**. Web UI at `:8888` (behind NPM `warpg.`) |
| **IPv6** | disabled on the router (deliberate) |

### 🏡 Home automation (CT 101)
Home Assistant (docker, host network) + Mosquitto MQTT + govee2mqtt (Govee cloud API) +
wyoming whisper/piper (voice) + TV integration over ADB (`androidtv_remote` + media-session polling)
+ WiZ/Hombli/Shelly/Tapo devices. Presence lighting was tried twice (ping, GPS geofence) and rejected —
only the Stremio rule survived (see skills).

### 📊 Monitoring & updates
- **Uptime Kuma** (11 monitors → Telegram on state change, after 2 retries).
- **pve-update-report** (Sun 08:00, systemd timer on PVE): pending updates, security updates, reboot-required,
  certificate expiry (<21 d), thin pool usage (≥70%), dump age and last vzdump status → Telegram.
- **unattended-upgrades** (security-only in guests, no automatic reboot).
- **SMART**: smartctl short/long tests + health daily on the 4 TB USB; PASSED.

---

## Backups & recovery

| Pipeline | What | Schedule | Target | Retention |
|---|---|---|---|---|
| **vzdump** | all guests (Nextcloud data dir excluded), snapshot mode, zstd | Sun 22:00 | `backup-4tb` NFS (4 TB USB via OMV) | 8 weekly + 3 monthly |
| **restic** | Nextcloud data + config.php + mariadb dump | daily 03:30 | OMV 4 TB (different disk) | keep-last 1 (`--group-by ""`) |
| **pve-config** | `/etc/pve`, storage/jobs cfg, priv keys (600) | daily 03:15 | `backup-4tb/pve-config` | 14 copies |

**Verified**: CT 106 restored to CT 199 and booted OK (then destroyed); `zstd -t` on latest dumps OK;
restic `check --read-data-subset=2%` clean; two file restores matched sha256; full restic backup 66 GiB in 8m25s (~131 MB/s).

---

## Security posture

- **fail2ban** on PVE host + CT 100–105 (sshd, proxmox, npm-scanner, nftables-multiport jails).
- **Warpgate** as single controlled SSH entry point with session audit (and per-target known hosts).
- **No exposed management ports**: only 80/443 (NPM) and WireGuard UDP; everything else LAN-only.
- SSH access is key-based and goes through the Warpgate bastion; keys are used for automation.
- Secrets never in git; tokens stored `chmod 600` on the hosts, referenced in docs by path only.
- Pinned container images (`nextcloud:35-apache`, `mariadb:10`, `vaultwarden/server:<ver>`) — no floating tags.
- Let's Encrypt wildcard TLS everywhere; HSTS via NPM.
- Discord: no self-rolled auth for internet-facing apps without SSO (only Authentik OIDC).
- Backups excluded from the SMB share on the 4 TB (`proxmox-backup/` is not shared).

---

## Automation

- **Hermes agent** (CT 104) — AI ops assistant: manages the lab over SSH, writes docs, runs health checks.
- systemd timers on PVE: `pve-update-report` (weekly), `pve-config-backup` (daily), SMART guard cron.
- Nextcloud cron every 5 minutes; restic timer on CT 105.
- Cloudflare DDNS + DuckDNS updated every 1 minute from CT 100 (WAN IP is dynamic).

---

## Design decisions (ADR-style)

| Decision | Why |
|---|---|
| Proxmox VE + one unprivileged LXC per service | isolation on a single host; per-guest snapshots and backups |
| Authentik as the only IdP (OIDC) | central SSO with MFA where the app supports OIDC |
| Nginx Proxy Manager + one wildcard cert | 29 hostnames behind one TLS endpoint, one renewal path |
| Mailcow + Brevo relay | real domain mail despite a dynamic residential WAN IP |
| AdGuard Home as LAN DNS | DoH upstreams, ad-block, exact internal rewrites |
| WireGuard on the router + Warpgate bastion | remote admin without exposing SSH/UI; session audit |
| vzdump + restic + PVE-config archive | recoverability at guest, data and host-config level |
| Uptime Kuma + weekly Telegram report | light monitoring plus a weekly health digest |

Full notes (context, alternatives, consequences): [`docs/decisions.md`](docs/decisions.md)

## Threat model in one screen

- **Surface:** 80/443 → reverse proxy, mail ports, WireGuard UDP — everything else LAN-only.
- **Auth:** SSO + TOTP where supported; app passwords for mail clients; hashed admin tokens.
- **Detection:** fail2ban, Uptime Kuma, weekly health report (certs/pools/backups), SMART guard, Warpgate audit.
- **Residual risk:** no off-site backup copy, flat LAN, single host (no HA).

Details: [`docs/threat-model.md`](docs/threat-model.md) · runbooks: [`docs/runbooks.md`](docs/runbooks.md)

## Lessons learned (short version)

1. **AdGuard OOMs under-tuned with 1 M+ filter rules** → larger memory limit, re-enable parental list after OOM.
2. **Mailcow cert is for `*.vantonopoulos.gr`** — connecting with the IP fails certificate validation;
   always use `mail.vantonopoulos.gr` (it resolves to the LAN IP via an exact rewrite).
3. **Mailbox TFA ⇒ IMAP needs app password**; and clearing a TFA-locked mailbox is not done by resetting
   its password (look at `MAILCOWAUTH: Login denied` vs `Password mismatch` logs).
4. **`sshd` reload after config change** can die with `Missing privilege separation directory: /run/sshd`
   in LXC → add `d /run/sshd 0755 root root` to `/etc/tmpfiles.d/sshd.conf`.
5. **An old `/etc/fstab` entry for a removed LV** put the PVE host into emergency mode → verify fstab
   before `lvremove`/`pvesm remove`.
6. **DDNS with a 5-minute cron** left 15 min of blackholed hostnames after a reboot → 1-minute cron + retries.
7. **Memory balloon is elastic** — a Windows guest can ask memory back; use `--memory 4096` for a hard cap.
8. **a stale Warpgate known-host key** closes the connection at `preauth` — refresh from `ssh-keyscan`.

Full write-ups: [`docs/lessons-learned.md`](docs/lessons-learned.md)

---

## Repository layout

```
├── README.md
├── LICENSE
├── tools/
│   └── gen_diagrams.py          # generates docs/diagrams/*.svg (stdlib only)
├── docs/
│   ├── architecture.md          # deeper architecture notes
│   ├── decisions.md             # ADR-style design decisions
│   ├── threat-model.md          # assets, adversaries, controls, residual risks
│   ├── runbooks.md              # ops: add guest/proxy/SSO app, restore, rotate, break-glass
│   ├── network.md               # network/DNS/WireGuard/Warpgate
│   ├── services.md              # per-guest details
│   ├── security.md              # hardening checklist
│   ├── backups.md               # backup + restore procedures
│   ├── lessons-learned.md       # incident log with root causes
│   ├── cv-bullets.md            # project entry for a CV / LinkedIn
│   ├── diagrams/                # architecture, network, mail, backup, SSO (SVG)
│   └── screenshots/             # Proxmox UI captures
└── configs/
    ├── nextcloud/               # docker-compose example + tuning files
    ├── systemd/                 # restic / report timers (examples)
    ├── adguard/                 # rewrites snippet
    ├── authentik/               # OIDC application checklist
    ├── warpgate/                # targets, keys, audit
    └── proxmox/                 # LXC config examples (CT 105, CT 112)
```

---

## Reproducing

This is a **living** single-host setup, not a one-click install. The `configs/` folder contains
sanitized examples of the important pieces (compose file, DB/PHP tuning, timers, AdGuard rewrites,
Warpgate targets, LXC device passthrough). Credentials, tokens and personal data are **not** in this repo
(placeholders like `CHANGE_ME`).

Reading order for a newcomer:
[`docs/architecture.md`](docs/architecture.md) → [`docs/network.md`](docs/network.md) →
[`docs/services.md`](docs/services.md) → [`docs/security.md`](docs/security.md) → [`docs/backups.md`](docs/backups.md)

---

## License

[MIT](LICENSE) — do whatever you like with the text and configs; no warranty.
