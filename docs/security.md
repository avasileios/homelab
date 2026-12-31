# Security posture

A checklist of what is hardened, what is deliberately open, and the reasoning.

## Attack surface — what the internet can reach

| Port (WAN) | Forwarded to | Notes |
|---|---|---|
| TCP 80 / 443 | 192.168.1.201 (NPM) | reverse proxy; 29 hosts. 80 redirects to 443 |
| UDP 51821 | MikroTik WireGuard | `homelab-vpn`, 10.0.0.0/28 |
| TCP 25/465/587/993 | 192.168.1.204 (Mailcow) | mail protocols |

Everything else (SSH, Proxmox UI 8006, databases, monitoring UIs) is **LAN-only**.
IPv6 is disabled on the router.

## Access control

- **SSO (OIDC) via Authentik** on Nextcloud, Proxmox VE and invoice-tracker. TOTP MFA available.
- **Warpgate bastion** for SSH: user `hermes` (key-only) and `admin`; targets = 15 CTs + PVE host;
  session audit (`TargetSessionStarted/Ended`, exact command logged). Recordings are off globally.
- SSH access is key-based (automation keys + the Warpgate bastion).
- Vaultwarden: registration closed (`SIGNUPS_ALLOWED=false`), invite-only; admin panel hash-protected.
- Mail: TOTP 2FA on the main mailbox ⇒ mail clients use **app passwords**; no-reply is a send-only
  mailbox with a sieve reject rule.
- Warpgate login protection: wrong passwords from NPM IP block the UI for everyone → raise
  `lp_ip_max_attempts` and unblock via admin API if locked.

## Host hardening

- **fail2ban** on PVE host and CTs 100–105 (jails: `sshd`, `proxmox`, `npm-scanner`, `nftables-multiport`).
- PVE host: `unattended-upgrades` deliberately **off** (kernel/pve updates need a window + reboot);
  report timer warns about pending updates.
- Guests: **security-only unattended-upgrades**, no auto-reboot, Docker repo excluded from auto-upgrade.
- Ping/SMTP banners minimal; `ServerTokens Prod` in Nextcloud's Apache tuning; `expose_php=Off`.
- UFW on CT 104 (Hermes).

## Secrets handling

- No credentials in this repo — placeholders only (`CHANGE_ME`), docs reference **paths** on the hosts.
- Server-side tokens are `chmod 600` files (e.g. `/etc/invoice-tracker.env`, `/root/.ak-token`,
  `/opt/vaultwarden/.env`, `/root/restic-nextcloud.pass`).
- API keys rotated when they leak into chat/transcripts (see lessons learned).
- Backups of `/etc/pve` (includes `priv/` keys) are stored `600` and **outside** the SMB share.

## TLS

- Single Let's Encrypt **wildcard** `*.vantonopoulos.gr` (DNS-01 through NPM), auto-renew, HTTP/2, HSTS.
- NPM → upstream services over LAN HTTP; self-signed TLS only inside the host (Vaultwarden) or behind NPM.
- Mailcow cert is the same wildcard; SMTP clients must connect via **hostname** `mail.vantonopoulos.gr`
  (the certificate is not valid for the IP).

## Backups as a security control

- Weekly **vzdump** (snapshot, zstd) to NFS on the OMV 4 TB disk; keep 8 weekly + 3 monthly.
- Daily **restic** for Nextcloud data/config/DB dump → OMV (different physical disk than the live data).
- Daily **PVE config** archive (incl. `/etc/pve` and `priv/`).
- Restore procedures tested (restore CT 106 → CT 199, boot OK; restic sha256 comparisons; `zstd -t`).

## Known trade-offs / accepted risks

- No VLAN segmentation: IoT devices and servers share 192.168.1.0/24 (home network simplicity).
- Admin UIs behind NPM rely on passwords/TOTP (no client-cert mTLS).
- The 4 TB USB disk has no off-site copy: it is the single backup target for vzdump.
  Off-site exists only for the restic repo? *(no — no off-site; documented gap)*
- After a fresh CT build the Warpgate own keys must be re-added to `authorized_keys`; otherwise the
  target fails after the banner.
