# Backups & recovery

Three independent pipelines, all ending up on the **4 TB USB disk** owned by OMV (CT 112, `.205`).
That disk is a *different physical device* than the NVMe/SATA disks that hold the live data.

![Backup flow](diagrams/backup-flow.svg)

## 1. Proxmox `vzdump` — whole guests

- Job: **Sunday 22:00**, all guests, `mode: snapshot`, `compress: zstd`, `mailnotification: failure`.
- Target storage: `backup-4tb` (NFS `192.168.1.205:/srv/dev-disk-by-uuid-26ee66e5…/proxmox-backup/vzdump`).
- **Exclude path:** the Nextcloud data dir (restic covers it; otherwise every dump would be 140 GB).
- Retention: `keep-weekly: 8`, `keep-monthly: 3`.
- Latest dump sizes: CT 103 (mail) ≈ 2.7 GB · VM 300 (win11) ≈ 30 GB · CT 105 (without data) ≈ small.
- Verification: `zstd -t` on the newest dumps; occasional restore to a scratch CT
  (`CT 106 → CT 199`, boot OK, then destroyed).

## 2. `restic` — Nextcloud data (daily 03:30)

- Timer: `nextcloud-restic.timer` on CT 105 → `nextcloud-restic.service`.
- Repo: `sftp:root@192.168.1.205:/srv/dev-disk-by-uuid-26ee66e5…/proxmox-backup/nextcloud`.
- What is included: `data/` (≈140 GB, user files), `config/config.php`, `mariadb-dump` (138 tables).
- Retention: `keep-last 1` with `--group-by ""` (a single snapshot kept, pruned after each backup).
- Repo password: `/root/.restic-nextcloud.pass` (CT 105) **and** `/root/nextcloud-restic-PASSWORD.txt` (PVE host).
  **Without it the repo is unrecoverable** — store it in the password manager too.
- Checks that were run: `restic check --read-data-subset=2%` (no errors), two restore tests with
  sha256 match, full backup 66 GiB in 8m25s (~131 MB/s).
- Timer exit status after each run: `systemctl show nextcloud-restic.service -p ExecMainStatus` → 0.

## 3. PVE config archive (daily 03:15)

- Script: `/usr/local/bin/pve-config-backup.sh`, timer `pve-config-backup.timer`.
- Archive: `/mnt/pve/backup-4tb/pve-config/pve-config-<ts>.tar.gz` — `/etc/pve`, storage.cfg, jobs.cfg,
  all lxc/qemu configs and `priv/` (shadow.cfg, CA keys, authorized_keys). **chmod 600**, keep 14.
- The script refuses to write if the 4 TB is not mounted or the archive is too small.
- Restore: `tar xzf pve-config-<ts>.tar.gz -C /` (or to a temp dir and copy pieces).

## What is *not* backed up

- The static sites' source is in the Nextcloud-backed area / repo.
- Logs and caches (not worth it).
- The 4 TB disk itself — it is the backup target; no second copy, no off-site. Accepted risk (documented).

## Monitoring & alerts

- `pve-update-report` (Sun 08:00 → Telegram) warns if the newest dump is older than 8 days or the last
  vzdump job status ≠ OK, plus certificate expiry (<21 d), thin pool ≥70%, pending updates.
- `smart-4tb.sh` on the PVE host: health check daily 08:00, short test Sun 03:00, long test 1st 04:00;
  writes `/run/smart-4tb-problem` and a syslog alert when health ≠ PASSED or reallocated/pending/CRC ≠ 0
  or temperature ≥ 50 °C. Log: `/var/log/smart-4tb.log`.

## Recovery playbook (short)

| Scenario | Steps |
|---|---|
| Single CT lost / corrupted | `pct restore <id> <latest vzdump .tar.zst> --storage <nvme-thin-1tb>`, check config/network, start |
| CT 105 Nextcloud files lost | `systemctl stop docker` → restore data from restic snapshot to the docker volume → `start` → DB dump restore if needed |
| PVE host reinstall | Install Proxmox → restore `/etc/pve` from `pve-config-<ts>.tar.gz` → import CT configs → restore guests from vzdump |
| 4 TB disk failure | Last resort: rebuild from the dumps on it (if readable) or the snapshot copy — there is no second copy. |

Restoring a CT:
```bash
# find the latest dump
ls -lt /mnt/pve/backup-4tb/dump/ | head
# restore to a new CT id (does not overwrite by default)
pct restore 999 /mnt/pve/backup-4tb/dump/vzdump-lxc-106-<ts>.tar.zst --storage nvme-thin-1tb
pct start 999 && pct enter 999
```
