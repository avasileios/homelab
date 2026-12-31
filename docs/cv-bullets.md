# CV / LinkedIn — project entry

## Short version (for a CV "Projects" section)

**Homelab — self-hosted infrastructure (Proxmox VE · Linux · Docker · OIDC SSO · Mail)**
2024 – present · [github.com/avasileios/homelab](https://github.com/avasileios/homelab)

- Designed and operate a 17-guest Proxmox VE environment (15 LXC + 2 VMs) on a single i7-8700 host;
  right-sized memory ceilings from ~46 GB to ~15 GB and added a memory-balloon strategy for the Windows VM.
- Built a self-hosted mail stack (Mailcow, 18 containers) with SPF/DKIM/DMARC, TLS-RPT, Let's Encrypt
  wildcard TLS, Brevo outbound relay, sieve filtering and TOTP-protected mailboxes with app passwords.
- Centralised authentication with Authentik (OIDC): SSO for Nextcloud, Proxmox VE and a custom Node.js
  invoice-tracking app; reverse proxy (Nginx Proxy Manager) with 29 virtual hosts behind a wildcard cert.
- Hardened the environment with fail2ban, WireGuard VPN, a Warpgate bastion with session audit and
  no exposed management ports; automated backups (weekly vzdump + daily restic + PVE config) with tested restores.
- Added monitoring and alerting: Uptime Kuma to Telegram, weekly security/update/certificate/backup report,
  SMART guard on the backup disk.

## Detailed bullets (if a longer section is allowed)

- **Platform:** Proxmox VE 9 on Intel i7-8700 (6c, 15.8 GB), LVM-thin NVMe/SATA storage, NFS backup target on
  an OMV-managed 4 TB USB disk; 15 unprivileged LXC containers and 2 VMs.
- **Identity:** Authentik OIDC provider integrated with Nextcloud (`user_oidc`), Proxmox OIDC realm and
  a custom Express app; TOTP MFA and self-service recovery flows; SMTP via own mail server.
- **Mail:** Mailcow 18-container deployment (postfix/dovecot/rspamd/sogo/…), Brevo relay for deliverability,
  DMARC quarantine + TLS-RPT, sieve rules, server-side sent copies, per-mailbox TOTP, backup/restore.
- **Data:** Nextcloud 35 (Apache + MariaDB + Redis) with tuned OPcache/InnoDB settings, 2 GB uploads,
  daily restic backup to an independent disk (restore-tested with sha256 checks).
- **Security:** fail2ban on host + containers, WireGuard `homelab-vpn`, Warpgate SSH bastion with
  audit, hardened MikroTik RouterOS with NAT/firewall rules, dynamic DNS automation.
- **Automation:** Hermes AI ops assistant managing the lab over SSH; systemd timers for reports/backups;
  unattended security upgrades; Cloudflare DDNS every minute.

## Keywords for a recruiter/LinkedIn search

Proxmox VE · LXC · Virtualization · Linux (Debian/Ubuntu) · Docker Compose · Nginx · Let's Encrypt ·
Cloudflare · MikroTik / RouterOS · Networking (NAT, VLAN-less LAN, WireGuard VPN) · Authentik · OIDC / SSO ·
Mailcow (Postfix, Dovecot, rspamd, DKIM/SPF/DMARC) · Nextcloud · MariaDB · Redis · restic · vzdump ·
Bash / Python automation · Monitoring (Uptime Kuma) · Security hardening (fail2ban, TLS, 2FA).

## Notes

- The repo is a living document; screenshots and diagrams are in `docs/`.
- No client/customer data is included; internal IPs are RFC1918.
