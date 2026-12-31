# Services & guest details

Everything is a Proxmox LXC container on `vmbr0` unless noted. All versions are as of the last audit
(Dec 2026). `127.0.0.1`-only ports are not exposed to the LAN.

## CT 100 — nginxproxymanager (`192.168.1.201`)

- 1 vCPU · 1024 MB · 8 GB rootfs (`nvme-thin-1tb`)
- **Nginx Proxy Manager** (native install under `/app`), OpenResty, admin `:81`.
- 29 active proxy hosts, wildcard TLS (`npm-3` certificate, Let's Encrypt DNS-01).
- DDNS updater scripts (`cloudflare-ddns.sh`, `duckdns-update.sh`) run every minute.
- fail2ban: `sshd`, `npm-scanner`.
- `http://192.168.1.201:81` → NPM admin (also `proxy.vantonopoulos.gr`).

## CT 101 — ubuntuhomeassist / Home Assistant (`192.168.1.202`)

- 3 vCPU · 3072 MB · 25 GB rootfs
- **Home Assistant** — docker (`/opt/homeassistant`, network_mode: host, image pinned `ghcr.io/home-assistant/home-assistant (pinned tag)`), `:8123`.
- **Mosquitto** (`/opt/mosquitto`) `:1883` with password file; **govee2mqtt** (pinned digest) for the Govee TV backlight.
- wyoming-whisper + wyoming-piper for voice (STT/TTS).
- Integrations: Android TV (ADB + androidtv_remote), WiZ/Hombli lights (static IPs), Shelly, Tapo, MQTT.
- TV watching state via template sensors + `dumpsys media_session` polling automation.
- Access: `https://homeassistant.vantonopoulos.gr` (via NPM).

## CT 102 — vaultwarden (`192.168.1.203`)

- 2 vCPU · 512 MB · 20 GB rootfs
- **Vaultwarden** native (`/opt/vaultwarden/bin/vaultwarden`), systemd unit, `ROCKET_TLS` self-signed on `:8000`, NPM terminates real TLS.
- `DOMAIN=https://vault.vantonopoulos.gr`, `SIGNUPS_ALLOWED=false`, `WEB_VAULT_ENABLED=true`.
- **SMTP** configured against Mailcow (`mail.vantonopoulos.gr:587`, STARTTLS, `no-reply@`) → invites & emergency-access mail work.
- Admin panel `/admin` protected by ADMIN_TOKEN stored as **argon2** hash; plaintext token in `/root/.vaultwarden-admin-token` (600).
- Accounts: owner + 2 guests (invited via admin panel). TFA (TOTP) supported; emergency access available.
- Backups: `/root/vw-data-*.tar.gz`, binary backups `/root/vaultwarden-<ver>.bin`.

## CT 103 — debianmail / Mailcow (`192.168.1.204`)

- 2 vCPU · **6144 MB** (was 4096 + 512 swap — raised after swap hit 100%) · 60 GB rootfs
- **Mailcow** (`/opt/mailcow-dockerized`, docker compose) — 18 containers:
  nginx, postfix, rspamd, dovecot, sogo, unbound, clamd, redis, mysql, memcached, acme, netfilter, watchdog, php-fpm, olefy, postfix-tlspol, ofelia, dockerapi.
- 7 mailboxes: `vasilis@`, `info@`, `admin@`, `postmaster@`, `abuse@`, `misc@`, `no-reply@` (5 GB each).
- Outbound via **Brevo relay** (`smtp-relay.brevo.com:587`); inbound MX `mail.vantonopoulos.gr`.
- SPF/DKIM/DMARC(p=quarantine)/TLS-RPT on Cloudflare; DKIM selector `dkim`.
- `sender_bcc` → `+sent` copy; sieve rejects mail to `no-reply@`; SOGo identities/signatures.
- TOTP 2FA on `vasilis@` & `admin` → IMAP/SMTP use **app passwords**.
- TLS: Let's Encrypt wildcard cert synced by cron on CT 104.
- 25/465/587/993 reachable from WAN via MikroTik NAT (hairpin for LAN).

## CT 104 — hermes (`192.168.1.207`)

- 6 vCPU · 4096 MB · 100 GB rootfs
- **Hermes agent** (the AI ops assistant that manages this lab), gateway `:9119`, dashboard `nikolina.vantonopoulos.gr`.
- `tvview` on `:8099` (Android TV adb screenshots over HTTP), `site-preview`.
- **fail2ban** (sshd + custom jails) + **ufw** enabled.
- SSH client config with Warpgate aliases (`ssh pve`, `ssh ctNNN`) and ControlMaster multiplexing.
- Runs the cron jobs for remote management, backups of docs, etc.

## CT 105 — nextcloud / sites (`192.168.1.206`)

- 6 vCPU · 4096 MB · **256 GB** rootfs (data inside docker volume)
- **Nextcloud 35** — docker compose (`/root/nextcloud-docker`):
  `nextcloud:35-apache` + `mariadb:10` + `redis:alpine`, `:8080` → `cloud.vantonopoulos.gr`.
- Tuning: OPcache 256 MB, APCu 128 MB, PHP memory 1 GB, upload 2 GB, `LimitRequestBody 2 GiB`;
  MariaDB buffer pool 1 GB, `innodb_flush_log_at_trx_commit=1`, slow query log 2 s.
- user_oidc provider `SSO` → Authentik (`https://auth.vantonopoulos.gr/application/o/nextcloud/`).
- **restic** backup daily 03:30 → OMV 4 TB (`nextcloud-restic.timer`), repo password on CT 105 + PVE host.
- Static sites: `/var/www/mysite` (apex + `cv.`), `/var/www/cv2` (`cv2.`) served on `:80`.
- `occ` cron every 5 min; setup checks clean except info-level log warnings.

## CT 106 — invoice-tracker (`192.168.1.209`)

- 1 vCPU · 512 MB · 10 GB rootfs
- Node (`/opt/node22`), Express + `better-sqlite3` (WAL), `/opt/invoice-tracker`, systemd `invoice-tracker.service`.
- Secrets in `/etc/invoice-tracker.env` (600), `COOKIE_SECURE=true`.
- Custom **OIDC SSO** in front of the app (`/api/me` 200 verified with Authentik user).
- URL: `vat.vantonopoulos.gr`.
- Backups: `invoice-tracker-2026-11-26_2350.tar.gz`, pre-expenses snapshot tar.

## CT 107 — uptimekuma (`192.168.1.208`)

- 1 vCPU · 512 MB · 4 GB rootfs (63% used — small)
- **Uptime Kuma** native (`/opt/uptime-kuma`) on `:3001` → `uptime.vantonopoulos.gr`.
- 11 monitors, 1 Telegram notification channel, `maxretries=2`.
- Backup in weekly vzdump.

## CT 108 — warpgate (`192.168.1.117`)

- 1 vCPU · 768 MB · 4 GB rootfs
- **Warpgate** (`/opt/warpgate/warpgate`), data `/opt/warpgate_data` (sqlite db, warpgate.yaml, certs).
- Listeners: SSH proxy `:2222`, web/admin `:8888`; MySQL/Postgres/K8s listeners disabled.
- Users: `admin` (admin role + homelab-admin), `hermes` (pubkey from CT 104), `nikolina` (limited).
- Targets: 15 CTs (`ct100-npm` … `ct114-authentik`, `ct201-debian`, plus `ct109-nametag`, `ct111-wyl`) + `proxmox`.
- SSH targets use `root` + Warpgate's own 3 public keys (in every CT's `/root/.ssh/authorized_keys`).
- Session audit via journal `TargetSessionStarted/Ended`.
- Web UI `warpg.vantonopoulos.gr` behind NPM; `login_protection_enabled` — raise `lp_ip_max_attempts`
  so 5 wrong passwords through NPM don't lock the whole UI (all logins appear from NPM IP .201).

## CT 109 — nametag (`192.168.1.215`)

- 2 vCPU · 3072 MB · 8 GB — **stopped by default** (personal CRM, Next.js + PostgreSQL 16).
- URL `papapan.vantonopoulos.gr` (NPM host currently disabled).
- Target `ct109-nametag` + alias `ssh ct109` exist.

## CT 111 — watchyourlan (`192.168.1.116`)

- 1 vCPU · 512 MB · 2 GB (sata-thin) — **stopped by default**.
- WatchYourLAN `:8840` — LAN device discovery with named devices.

## CT 112 — omv / OpenMediaVault (`192.168.1.205`)

- 4 vCPU · 1024 MB · 10 GB rootfs (sata-thin) + **4 TB USB** (`/dev/sdb1`, ext4 label `data-4tb`)
- **OpenMediaVault 7** (Debian), privileged LXC with device passthrough:
  `lxc.cgroup2.devices.allow b 8:16/8:17`, `c 21:1` (sg), `lxc.mount.entry` for `/dev/sdb`, `/dev/sdb1`, `/dev/sg1`, `/dev/disk`.
- Serves **NFS** `backup-4tb` (→ PVE vzdump, PVE config, restic repo) and **SMB** `[Data]`.
- Host's `/srv/…/proxmox-backup` is the NFS path; web UI `omv.vantonopoulos.gr`.

## CT 113 — dns / AdGuard Home (`192.168.1.213`)

- 1 vCPU · **1024 MB** · 4 GB — **1 GB is the minimum** for >1 M filter rules (see lessons learned).
- **AdGuard Home** (`/opt/AdGuardHome`), native systemd, UI `:3000` → `dns.vantonopoulos.gr`.
- DoH upstream Cloudflare+Quad9, bootstrap 1.1.1.1/9.9.9.9; ~1.4 M rules.
- Rewrites: `*.vantonopoulos.gr → 192.168.1.201`, `mail. → 192.168.1.204`, `auth.lan`/`authentik.lan` → `.218`.

## CT 114 — authentik (`192.168.1.218`)

- 2 vCPU · 2048 MB · 16 GB rootfs
- **Authentik** (community-scripts native build): server + worker + PostgreSQL + Redis(embedded), Python 3.
- `base_url: https://auth.vantonopoulos.gr` (NPM host 45), `auth.lan`/`authentik.lan` → .218.
- Admin `vasilis` — password file on CT 104, API token `/root/.ak-token` (CT 114).
- OIDC provider `nextcloud` (`qNww…` client), Proxmox OIDC realm, invoice-tracker OIDC.
- SMTP: `mail.vantonopoulos.gr:587` STARTTLS, user `no-reply@`, verified.
- Self-registration disabled; recovery flow with email.

## CT 201 — debiantest (`192.168.1.199`)

- 4 vCPU · 512 MB · 100 GB rootfs — Debian, idle. Kept as a scratch/test container.

## VM 300 — win11 (`192.168.1.210`)

- 4 vCPU · 8192 MB with **balloon 4096** · 64 GB on sata-thin · `onboot: 0` (owner starts on demand).
- Windows 11 Pro + AtlasOS, q35/OVMF/vTPM, e1000 NIC on vmbr0.
- Console via noVNC.
- `qm monitor 300 balloon 4096` shrinks it live (RSS 8.1 → 4.1 GB).

## VM 200 — pfsense (retired)

- 2 vCPU · 4096 MB · 20 GB (sata) — **stopped, intentionally kept** (3 NICs on vmbr0/vmbr99/vmbr10). Do not delete unless the owner decides.

---

## Ports cheat-sheet

| Service | Port | Exposure |
|---|---|---|
| NPM admin | 81 | LAN |
| NPM HTTP/HTTPS | 80/443 | Internet |
| Home Assistant | 8123 | via NPM |
| Vaultwarden | 8000 (TLS self-signed) | via NPM |
| Nextcloud | 8080 | via NPM |
| invoice-tracker | 3000 | via NPM |
| Uptime Kuma | 3001 | via NPM |
| AdGuard | 3000 UI, 53 DNS | UI via NPM, DNS LAN |
| Authentik | 9443 internal | via NPM (auth.) |
| Warpgate | 2222 SSH, 8888 UI | LAN (UI also via NPM `warpg.`) |
| Mailcow | 25/465/587/993 + web | Internet (NAT) |
| WireGuard | 51821/udp | Internet |
