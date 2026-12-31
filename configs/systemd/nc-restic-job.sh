#!/bin/bash
# Nextcloud backup job (CT 105 /usr/local/bin/nc-restic-job.sh)
# logical DB dump + data dir + config.php -> restic repo on the OMV 4TB disk
set -u
export RESTIC_REPOSITORY="sftp:root@192.168.1.205:/srv/dev-disk-by-uuid-26ee66e5-8591-4316-83f4-7c3d99ccb123/proxmox-backup/nextcloud"
export RESTIC_PASSWORD_FILE=/root/.restic-nextcloud.pass
export RESTIC_CACHE_DIR=/var/cache/restic
DUMPDIR=/root/nc-db-dumps
VOL=/var/lib/docker/volumes/nextcloud-docker_nextcloud/_data
mkdir -p "$DUMPDIR" "$RESTIC_CACHE_DIR"

echo "[$(date -u +%F\ %H:%M:%S)] dump DB"
docker exec nextcloud-db sh -c 'mariadb-dump --single-transaction --quick -uroot -p"$MYSQL_ROOT_PASSWORD" nextcloud' 2>/dev/null \
  | gzip > "$DUMPDIR/nextcloud-$(date +%F).sql.gz"
SZ=$(stat -c %s "$DUMPDIR/nextcloud-$(date +%F).sql.gz" 2>/dev/null || echo 0)
if [ "$SZ" -lt 500000 ]; then
  echo "[error] DB dump too small ($SZ bytes) — aborting so we never store a half dump"
  rm -f "$DUMPDIR/nextcloud-$(date +%F).sql.gz"
  exit 1
fi
echo "[ok] dump $(numfmt --to=iec "$SZ")"
ls -1t "$DUMPDIR"/nextcloud-*.sql.gz 2>/dev/null | tail -n +8 | xargs -r rm -f

echo "[$(date -u +%F\ %H:%M:%S)] restic backup"
restic backup "$VOL/data" "$VOL/config" "$DUMPDIR" \
  --exclude 'nextcloud.log*' --exclude 'updater-*' --exclude '*.part' \
  --tag nextcloud-data --quiet
RC=$?
if [ $RC -ne 0 ]; then echo "[error] restic backup exit $RC"; exit $RC; fi

echo "[$(date -u +%F\ %H:%M:%S)] retention"
restic forget --tag nextcloud-data --keep-last 1 --group-by "" --prune --quiet
echo "[done] $(date -u +%F\ %H:%M:%S)"
restic snapshots --compact 2>/dev/null | tail -4
