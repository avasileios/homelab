# Runbooks — routine operations

Commands are shown for the jump host (`ssh pve` = the PVE node through the Warpgate bastion,
`ssh ctNNN` = a container). On a home network you can use `pct exec`, `qm` etc. directly on the host.

## Add a new LXC guest

1. **Snapshot nothing yet** (new guest). Create from a template on the `nvme-thin-1tb` storage, unprivileged.
2. Static IP on `vmbr0` (e.g. `.219/24`, gw `.1`), hostname, `onboot: 1`.
3. Set the memory limit after measuring actual usage for a day.
4. `apt update && apt upgrade`; enable **security-only unattended-upgrades** (no auto-reboot).
5. Add the Warpgate **own public keys** to `/root/.ssh/authorized_keys` (comment `warpgate`).
6. In Warpgate (admin UI or sqlite, see `configs/warpgate/README.md`):
   - create target `ctNNN-<short>` → `host:22`, user `root`, auth PublicKey,
   - attach role `homelab-admin`, register the host key from `ssh-keyscan <ip>`,
   - add the SSH alias on the ops host (`~/.ssh/config`).
7. Add an **Uptime Kuma** monitor for the public endpoint (if any).
8. Reverse proxy: NPM → new host → `ip:port` with the wildcard cert.
9. Confirm the weekly vzdump covers it (job = all guests, exclude only Nextcloud data).
10. Document it: `docs/services.md`, diagram guest list if it belongs to the inventory.

## Add a reverse-proxy host (NPM)

1. DNS: add `CNAME <name> → vantonopoulos.gr` on Cloudflare (DNS-only) — the wildcard already covers it.
2. NPM → Proxy Hosts → Add: domain, forward `http://<ip>:<port>`, block common exploits, websockets.
3. TLS tab: select the wildcard `*.vantonopoulos.gr` cert, force HTTPS, HTTP/2.
4. If the hostname must go to **Cloudflare** instead of NPM, add an exact AdGuard rewrite (`<name> → CF anycast IPs`).
5. Test from LAN and from a public vantage point; add to monitoring.

## Add an SSO app (Authentik)

1. Authentik → Providers → Create OIDC provider (confidential), set redirect URI(s); note `client_id`/`client_secret`.
2. Authentik → Applications → Create (name, slug, provider). The slug becomes the discovery URL
   `https://auth.vantonopoulos.gr/application/o/<slug>/.well-known/openid-configuration`.
3. Configure the app (see `configs/authentik/OIDC-checklist.md`); when a login button shows
   «Login with <identifier>», the identifier is the provider identifier.
4. Test the full redirect; map claims (email, name, uid) to a local user.

## Restore a guest from vzdump

```bash
# list the newest dumps
ls -lt /mnt/pve/backup-4tb/dump/ | head
# restore to a NEW id so nothing existing is overwritten
pct restore 999 /mnt/pve/backup-4tb/dump/vzdump-lxc-<id>-<ts>.tar.zst --storage nvme-thin-1tb
pct start 999 && pct enter 999   # check services
# when satisfied: stop, change VMID/network if needed, swap in
```

`zstd -t <dump>` should report OK before restoring.

## Restore Nextcloud files / DB from restic

```bash
# on the Nextcloud CT
systemctl stop docker docker.socket     # freeze writes
restic snapshots --compact
restic restore latest --target /tmp/nc-restore
# data → back into the docker volume path, config.php, DB dump .sql.gz (138 tables)
# DB: gunzip -c dump.sql.gz | docker exec -i nextcloud-db sh -c 'mariadb -uroot -p"$MYSQL_ROOT_PASSWORD" nextcloud'
systemctl start docker
docker compose -f /root/nextcloud-docker/docker-compose.yml up -d
```
Verify: `/status.php` 200, login page 200, a known file exists (compare sha256).

## Restore the PVE host configuration

Config archive: `/mnt/pve/backup-4tb/pve-config/pve-config-<ts>.tar.gz` (includes `/etc/pve`, storage/jobs,
`priv/`). On a fresh host: install Proxmox, extract the archive over `/` (or copy individual files),
then restore guests from vzdump. Network config (`/etc/network/interfaces`) is in the archive too.

## Rotate a secret

- Generate a new password/token with `openssl rand -base64 24` (or the app's own generator).
- Update the host file (`chmod 600`) **and** the app config/systemd environment; restart the service.
- For mail: mailbox 2FA ⇒ create a new **app password** (protocols: imap/smtp), test IMAP+SMTP, delete the old one.
- For the IdP: re-issue the client secret; update the app's environment; test the SSO redirect.
- Never commit any of it.

## Break-glass (lockout)

- **Warpgate admin locked / OTP lost:** from the PVE host (`pct exec 108`): inspect `users`, `credentials_otp`
  in `/opt/warpgate_data/db/db.sqlite3`; remove the OTP credential and reset `credential_policy` to password (see notes).
  For an IP block: admin API `DELETE /login-protection/blocked-ips` with `{"ip":"…"}`.
- **Vaultwarden admin token lost:** restore `ADMIN_TOKEN` hash from a backup or regenerate
  (`/opt/vaultwarden/bin/vaultwarden hash`), or use the admin panel's hashed token stored in `/root`.
- **Forgotten CT root password:** `pct exec <id> -- chpasswd` from the host.
- **Host unreachable:** direct console/keyboard; `vmbr0` up? OMV/NFS failing should not block boot
  (`nofail` mounts, no hard dependency).
- **Nextcloud broken after an upgrade:** take a snapshot before upgrading; `pct rollback` or `restore`
  from the previous vzdump; DB dump kept per day.

## Routine calendar

| When | What |
|---|---|
| every minute | DDNS update (WAN IP → Cloudflare/DuckDNS) |
| daily 03:15 / 03:30 | PVE config archive · restic Nextcloud backup |
| daily 08:00 | SMART health check on the 4 TB disk |
| weekly Sun 03:00 / 22:00 | SMART short test · **vzdump** all guests → 4 TB |
| weekly Sun 08:00 | update/cert/backup report → Telegram |
| weekly (manual) | review pending updates; apply non-security on a window with snapshots |
| monthly | SMART long test (1st), restore spot-check, review secrets |

## Useful one-liners

```bash
# what changed / is pending on the host
apt list --upgradable
# live memory of all containers
for id in $(pct list | awk 'NR>1{print $1}'); do printf "%s %s\n" $id "$(cat /sys/fs/cgroup/lxc/$id/memory.current 2>/dev/null)"; done
# backups: newest dump + integrity
ls -lt /mnt/pve/backup-4tb/dump/*.zst | head -3
zstd -t /mnt/pve/backup-4tb/dump/<newest>.zst
# verify SSH through the bastion
for a in pve ct100 ct101 ct102 ct103 ct104 ct105 ct106 ct107 ct108 ct112 ct113 ct114 ct201; do printf "%-6s " $a; ssh $a hostname; done
```
