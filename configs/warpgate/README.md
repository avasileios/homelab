# Warpgate bastion (CT 108, 192.168.1.117)

Warpgate — SSH proxy `:2222`, web/admin UI `:8888` (`/@warpgate`).
Data dir `/opt/warpgate_data` (sqlite DB, `warpgate.yaml`, TLS material).

## Users & roles

| User | Auth | Roles |
|---|---|---|
| `admin` | password + TOTP (admin UI) | `admin` (admin API) + `homelab-admin` (targets) |
| `hermes` | public key (CT 104 `/root/.ssh/id_ed25519.pub`) | `homelab-admin` |
| `nikolina` | (limited) | `Nikolina` |

## Targets (all `kind=ssh`, `username=root`, `auth=PublicKey` → Warpgate's own client keys)

| Target | Host:port | Role |
|---|---|---|
| `proxmox` | 192.168.1.200:22 | homelab-admin |
| `ct100-npm` | 192.168.1.201 | homelab-admin |
| `ct101-ha` | 192.168.1.202 | homelab-admin |
| `ct102-vault` | 192.168.1.203 | homelab-admin |
| `ct103-mail` | 192.168.1.204 | homelab-admin |
| `ct104-hermes` | 192.168.1.207 | homelab-admin |
| `ct105-nextcloud` | 192.168.1.206 | homelab-admin |
| `ct106-invoice` | 192.168.1.209 | homelab-admin |
| `ct107-kuma` | 192.168.1.208 | homelab-admin |
| `ct108-warpgate` | 192.168.1.117 | homelab-admin |
| `ct109-nametag` | 192.168.1.215 | homelab-admin |
| `ct111-wyl` | 192.168.1.116 | homelab-admin |
| `ct112-omv` | 192.168.1.205 | homelab-admin |
| `ct113-dns` | 192.168.1.213 | homelab-admin |
| `ct114-authentik` | 192.168.1.218 | homelab-admin |
| `ct201-debian` | 192.168.1.199 | homelab-admin |

## SSH syntax

```bash
ssh "hermes#ct113-dns"@192.168.1.117 -p 2222      # pick a target directly
ssh "admin#proxmox"@192.168.1.117 -p 2222          # prompts for Warpgate password (+OTP)
```
Without `user#target` Warpgate shows the target menu.
On CT 104 there are aliases: `ssh pve`, `ssh ct100` … `ssh ct201` (ControlMaster multiplexing).

## Keys

- Warpgate's **own client keys** (`GET /@warpgate/admin/api/ssh/own-keys`): ed25519, rsa, mldsa44-ed25519.
  They are appended to `/root/.ssh/authorized_keys` on every target (`# warpgate`).
  **A rebuilt CT needs them re-added** or the session closes right after the banner (`[preauth]` in the CT sshd log).
- Host keys: `known_hosts` in the sqlite DB (`host, port, key_type, key_base64`).
  After a rebuild refresh them from `ssh-keyscan -t ed25519 <ip>` — filter the `#` comment lines:
  `ssh-keyscan … | grep -v '^#' | awk 'NF>=3{print $3}'`.
- Admin API: cookie session (`POST /@warpgate/api/auth/login`) or `x-warpgate-token: <token>`.
  If the admin UI password was changed and the old `.env` value answers 401, edits can be made directly
  in sqlite (`/opt/warpgate_data/db/db.sqlite3`) and verified by a real SSH session.

## Login protection

- After repeated failed logins an IP is blocked. Behind NPM every login comes from 192.168.1.201 →
  raise `lp_ip_max_attempts` (parameters) so wrong passwords don't lock the whole UI.
- Unblock via admin API: `GET /login-protection/blocked-ips`, `DELETE /login-protection/blocked-ips`
  body `{"ip":"192.168.1.201"}`.

## Session audit

`journalctl -u warpgate | grep audit` — `UserAuthenticated1`, `TargetSessionStarted1` / `TargetSessionEnded1`,
and the exact command for exec channels. Global **recordings are disabled** (`parameters.recordings_enable = false`);
old recordings stay on disk until deleted.
