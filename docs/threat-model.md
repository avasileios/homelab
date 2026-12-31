# Threat model (lightweight)

What we protect, from whom, and with what. Not a formal STRIDE; a practical home-lab view.

## Assets (ranked)

1. **The vault** — personal credentials (Vaultwarden); its contents are E2E encrypted.
2. **Mail** — the domain's mailboxes (password resets, 2FA codes).
3. **Identity provider** — Authentik (who can log into which app).
4. **Files & photos** — Nextcloud data.
5. **Infrastructure access** — SSH/PVE/Warpgate credentials and configs.
6. **Backups** — the 4 TB disk (already contains everything above in restorable form).
7. **Availability** — the 17 guests and the services behind NPM.

## Adversaries

| Adversary | Capability | Typical entry |
|---|---|---|
| Internet scanner / bot | port scans, credential stuffing on exposed logins | HTTPS login pages, mail ports |
| Opportunistic attacker | exploits public CVEs, weak passwords | outdated service versions, unpatched host |
| Malware on a LAN device (IoT) | network traffic on the flat LAN | laterally reaching LAN-only services |
| Lost/stolen device | device credentials | browser sessions, WireGuard keys |
| Dishonest or compromised external user | has a Vaultwarden account (friends) | E2E encryption limits what they can see |

## Trust boundaries & controls

| Boundary | Controls |
|---|---|
| Internet → NPM (80/443) | TLS (wildcard LE), HSTS, HTTP/2, fail2ban on NPM probes, SSO+MFA on the important apps, strong per-app passwords elsewhere, NPM default site redirects unknown hosts |
| Internet → mail ports | SPF/DKIM/DMARC (p=quarantine), rspamd scoring, ClamAV, TLS, mailbox TOTP 2FA + app passwords, sieve rejects |
| Internet → WireGuard | key-only, no password; split tunnel; peers are the owner's devices |
| VPN → LAN | full LAN access by design (owner devices only); firewall on router; management UIs exposed only behind auth |
| LAN → services | services bind on LAN; management ports not published; admin via Warpgate with audit |
| Host root / guest root | SSH keys + bastion; secrets `chmod 600`; no secrets in git; snapshots before risky changes |
| Backup disk | NFS/SMB share in a separate directory; PVE config archive `600` outside the SMB share; restic repo password held separately |

## Controls in place (map)

- **Authentication:** SSO (Authentik OIDC) on Nextcloud/Proxmox/invoice-tracker; TOTP on mailboxes and the vault; admin panel hashes (Vaultwarden argon2); API tokens hashed.
- **Least exposure:** internet-facing = 80/443 + mail ports + WireGuard. Everything else LAN-only. IPv6 off.
- **Brute-force protection:** fail2ban jails (sshd/proxmox/npm-scanner) on host + CTs 100–105; Warpgate login protection (behind NPM: raise the attempt threshold); TOTP.
- **Patching:** security-only `unattended-upgrades` in guests; weekly report of non-security updates; pinned container images + deliberate upgrades with snapshots.
- **Detection:** Uptime Kuma → Telegram; weekly health report (certs, pools, backup age, pending updates); SMART guard on the backup disk; Warpgate audit log.
- **Recovery:** weekly vzdump + daily restic + daily PVE-config, with restore tests; documented runbooks.

## Residual risks (accepted, known)

1. **No off-site backup** — the 4 TB disk is the only backup target; fire/theft/flood would take live data and backups. (Next step: an off-site copy of the restic repo, e.g. free-tier object storage or a friend's server.)
2. **Flat LAN** — IoT devices share the segment with the servers. (Next step: VLANs or a firewall rule set on the router if it becomes a concern.)
3. **Single host, no HA** — hardware failure = downtime until restore on new hardware.
4. **Residential WAN + dynamic IP** — DDNS loop keeps names close, but there is a short window after an IP change.
5. **Self-hosted mail reputation** depends on the Brevo relay (free tier limits).
6. **No IDS/IPS** beyond fail2ban.
7. **Public repo** reveals architecture/versions (mitigated: no secrets, no exact versions, no exposed-port details in docs).

## Next steps (if the lab keeps growing)

- Off-site restic copy (3-2-1 rule).
- Separate network segment for IoT.
- Hardware key (YubiKey/FIDO2) or passkey for the IdP administrator.
- External black-box uptime check (outside the LAN).
