#!/usr/bin/env bash
# Oracle 独立实例备份；不删除历史备份，不读取本机数据库。
set -euo pipefail
umask 077

turb_root="${TURB_BACKUP_SOURCE_ROOT:-/srv/apps/turb-gpt-free-register}"
turb_backup_root="${TURB_BACKUP_ROOT:-/srv/backups/turb-gpt-free-register}"
turb_container="${TURB_BACKUP_PG_CONTAINER:-postgres}"

test -f "$turb_root/.env"
turb_root="$(cd "$turb_root" && pwd -P)"
test -x "$turb_root/.venv/bin/python"
mkdir -p "$turb_backup_root"
chmod 700 "$turb_backup_root"
exec 9>"$turb_backup_root/.backup.lock"
flock -n 9 || exit 0
turb_destination="$(mktemp -d "$turb_backup_root/$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX")"
install -m 600 "$turb_root/.env" "$turb_destination/bootstrap.env"
# 只读取本次已经复制的配置，避免备份期间配置更新造成目标与回执不一致。
turb_module="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -P)/core/storage/maintenance/backup.py"
turb_target="$("$turb_root/.venv/bin/python" -B "$turb_module" target "$turb_destination/bootstrap.env" "$turb_container")"
read -r turb_container_id turb_database <<< "$turb_target"
# systemd 的 root 没有 sudo 的调用者身份；仅为本次命令信任明确的源码目录。
git -c "safe.directory=$turb_root" -C "$turb_root" rev-parse HEAD > "$turb_destination/commit.txt"
"$turb_root/.venv/bin/python" -B "$turb_module" export "$turb_container_id" "$turb_database" "$turb_destination"
mv "$turb_destination/database.dump.pending" "$turb_destination/database.dump"
touch "$turb_destination/COMPLETE"
printf 'Turb 配套备份完成：%s\n' "$turb_destination"
