# Lessons learned — incident log

Real things that broke, the root cause, and the fix. This is the most useful part of the repo.

## 1. AdGuard Home OOM at 512 MB

- **Symptom:** DNS stopped answering; parental list `enabled=false, rules=0` after restart.
- **Cause:** the container had 512 MB and >1.1 M filter rules; kernel killed the process
  (`oom_memcg=/lxc/113`, anon-rss 485 MB).
- **Fix:** `pct set 113 -memory 1024 -swap 512` (live); re-enable the list; stress test refresh peaked at 362 MB.
- **Lesson:** big blocklists need ≥1 GB RAM; check `dmesg | grep oom` and cgroup memory stats first.

## 2. Mailcow swap 100 % (RAM was fine)

- **Symptom:** swap bar red on the PVE summary (`512/512 MiB`), RAM 1.8 GB free.
- **Cause:** stale swapped pages from ClamAV/rspamd/mariadb; memory pressure 0, no OOM.
- **Fix:** `pct set 103 -memory 6144 -swap 2048` live → swap ~25 %.
- **Lesson:** swap usage alone isn't pressure; look at `memory.pressure` and free RAM.

## 3. SMTP relay cert hostname mismatch

- **Symptom:** Vaultwarden invitation returned `500`:
  `invalid peer certificate: certificate not valid for name "192.168.1.204"; certificate is only valid for "*.vantonopoulos.gr"`.
- **Cause:** `SMTP_HOST` was the IP, while the cert is the NPM wildcard.
- **Fix:** `SMTP_HOST=mail.vantonopoulos.gr` (AdGuard exact rewrite → .204, same cert).
- **Lesson:** always use the hostname for TLS services inside the LAN.

## 4. Mailbox 2FA blocks IMAP/SMTP (app passwords, not password resets)

- **Symptom:** Outlook says «wrong credentials»; logs on the mailcow boxes:
  `docker logs php-fpm-mailcow-1` → `MAILCOWAUTH: Login denied ... service imap`
  (password OK, TFA blocks basic auth) vs `Password mismatch (SHA1 …)` (really wrong password).
- **Cause:** TOTP 2FA is enabled on the mailbox; mail clients need an **app password**.
- **Fix:** `POST /api/v1/add/app-passwd` with `protocols:["imap_access","smtp_access"]`, tested IMAP + SMTP login.
- **Lesson:** when TFA is on, never “reset the mailbox password” — issue an app password instead.
- *(Also learned: the mailcow API `edit/mailbox` password change reported success but didn't update the hash.
  Reliable fallback: `doveadm pw -s BLF-CRYPT` → SQL update; PHP `password_verify` needs the
  `{BLF-CRYPT}` prefix stripped.)*

## 5. `sshd` reload died: missing `/run/sshd`

- **Symptom:** after a `systemctl reload ssh` on several CTs, `ssh.service` → `failed`,
  `Missing privilege separation directory: /run/sshd`, `fatal: Cannot bind any address`.
- **Fix:** `mkdir -p /run/sshd && chmod 755 /run/sshd; systemctl start ssh`
  + `/etc/tmpfiles.d/sshd.conf` → `d /run/sshd 0755 root root` so it survives reboots.
- **Lesson:** LXC containers don't always have the ssh tmpfiles snippet; add it explicitly.

## 6. PVE host landed in emergency mode after a reboot

- **Symptom:** boot stops: `Timed out waiting for device /dev/extra-vg/backup-lv`.
- **Cause:** `/etc/fstab` still referenced an LV that had been removed earlier (`pvesm remove` + `lvremove`)
  — a hard dependency on a nonexistent device.
- **Fix:** comment/remove the fstab line, `findmnt --verify`.
- **Lesson:** before removing an LV, grep `/etc/fstab`, `/etc/systemd/system/*.mount`, systemd units;
  use `nofail` for optional mounts.

## 7. DDNS stale after a reboot (15 min of dead names)

- **Symptom:** all services “down” for 15 min after a host reboot; the WAN IP had changed.
- **Cause:** the DDNS cron was every 5 minutes without retry, and the first runs failed while the network was still down.
- **Fix:** cron every **1 minute** + `@reboot` + retry ×5 on the API; weekly report warns if
  DNS ≠ WAN IP.
- **Lesson:** dynamic WAN + DDNS needs a tight loop and retries.

## 8. Cloudflare Zero Trust access experiment (reverted)

- Explored publishing internal web apps through Cloudflare Access (cloudflared tunnel + Access app +
  One-time PIN IdP + App Launcher) — the flow worked end-to-end.
- Gotchas: Access apps need **`allowed_idps`** set explicitly (else «no login methods»);
  `PATCH /access/apps/{id}` is 405 → merge + `PUT`; a local wildcard rewrite hides the Cloudflare
  hostname, so an exact rewrite is needed.
- **Reverted** the same day; nothing of it is left in production.

## 9. Memory balloon is elastic, not a cap

- Setting `balloon: 4096` on a running VM does nothing until a stop/start or
  `qm monitor 300 balloon 4096`. After that the guest can still ask memory back (Windows did: 4096 → 6579).
- For a **hard** cap set `memory: 4096` (needs restart).

## 10. Warpgate after a rebuilt CT

- A rebuilt container has new host keys and no Warpgate own keys → `ssh ctNNN` dies after the banner
  (`Connection closed … [preauth]` in the CT's sshd log).
- **Fix:** add Warpgate's 3 own public keys (`GET /ssh/own-keys`) to `/root/.ssh/authorized_keys` of the CT,
  refresh the host key in Warpgate's `known_hosts` from `ssh-keyscan` (filter `#` comment lines!),
  and make sure the target exists. For the mail host, the stale target `ct103-wg` was replaced by `ct103-mail`.

## 11. “Stale filecache entry” after OIDC testing (Nextcloud)

- Log had 68 errors around one file ID: `files: Backends provided no user object for …`,
  plus 4 `user_oidc: Could not reach the provider` (during Authentik restarts).
- Not recurring; left as is. If it happens again: `occ files:scan --all` / check `oc_filecache`.

## 12. The 'Set up → 1 warning' DB tuning path

- Nextcloud's database advisor reported *On-disk temp tables* (86 % of temp tables on disk) even though
  `tmp_table_size`/`max_heap_table_size` were already 64 M (recommended value). Nextcloud's own large BLOB
  temp tables force on-disk anyway. No action taken (would be 128 M + db restart for no measurable gain).

---

## Things that worked well (keep doing)

- **Snapshot before any change**, delete afterwards.
- **Verify after every action** with a real request (HTTP code, IMAP login, SSH hostname, `zstd -t`).
- **Report through cron to Telegram** (weekly): certs, pools, backup age — it caught things early.
- **Pinned image tags** and explicit `docker compose` files — upgrades are deliberate.
