# configs/

Sanitized examples of the real configuration — **no secrets** (placeholders `CHANGE_ME`).
Each section's README explains where the real file lives on the homelab.

## Contents

| Path | From | Notes |
|---|---|---|
| `nextcloud/docker-compose.example.yml` | CT 105 `/root/nextcloud-docker/docker-compose.yml` | pinned images, tuning files mounted read-only |
| `nextcloud/db-tuning.cnf` | CT 105 `/root/nextcloud-docker/db-tuning.cnf` | MariaDB tuning (copied as-is) |
| `nextcloud/php-tuning.ini` | CT 105 | OPcache/APCu/PHP limits (as-is) |
| `nextcloud/apache-tuning.conf` | CT 105 | mpm_prefork + 2 GiB body limit (as-is) |
| `systemd/nextcloud-restic.service/.timer` | CT 105 | daily restic timer |
| `systemd/nc-restic-job.sh` | CT 105 `/usr/local/bin/` | dump → restic → retention |
| `systemd/pve-update-report.timer` | PVE host | weekly report example (timer only) |
| `adguard/rewrites-snippet.yaml` | CT 113 `/opt/AdGuardHome/AdGuardHome.yaml` | the `rewrites:` section only |
| `authentik/OIDC-checklist.md` | CT 114 | how the OIDC apps are wired |
| `warpgate/README.md` | CT 108 | targets, keys, audit |
| `proxmox/ct-105.conf.example` | `/etc/pve/lxc/105.conf` | LXC config (sanitized) |
| `proxmox/ct-112.conf.example` | `/etc/pve/lxc/112.conf` | privileged + USB passthrough (sanitized) |
