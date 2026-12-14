# -*- coding: utf-8 -*-
"""
业务数据持久化兼容重导出门面。

账号、注册任务、邮箱池与 Codex 凭证仓储实现已全部下沉至各自领域包；
本模块仅保留兼容重导出、测试兼容快照接缝，以及两项仍有外部消费者的
兼容导出（``generic_api_emails`` 与 ``domain_emails``）注册点。
"""
import json
import logging
from pathlib import Path
from typing import Any

from core.storage import compat_export, postgres as postgres_store, records as record_store
from core.storage._common import (  # noqa: F401
    _LOCK,
    _PLAN_CHECK_QUEUE_STALE_SECONDS,
    _PLAN_CHECK_STALE_SECONDS,
    _POOL_SOURCE_SPECS,
    _find_by_email,
    _locked_row_by_email,
    _now,
    _now_utc,
    _patch_account,
    _patch_row_and_export,
)
from core.runtime.paths import compatibility_data_root, task_log_root

logger = logging.getLogger(__name__)

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_DATA_DIR = compatibility_data_root(_PROJECT_ROOT)
_LOG_DIR = task_log_root(legacy_default=_PROJECT_ROOT / "logs")


class SnapshotConflictError(RuntimeError):
    """旧兼容快照试图覆盖已被其他事务修改的行。"""

_GENERIC_API_EMAIL_JSON = _DATA_DIR / "用于注册的API邮箱.json"
_GENERIC_API_EMAIL_TXT = _DATA_DIR / "用于注册的API邮箱.txt"
# 历史路径仅保留给兼容返回字段和隔离测试，不再自动生成或清理文件。
_CODEX_DIR = _PROJECT_ROOT / "codex_accounts"
_CODEX_EXPORT_STATE = _PROJECT_ROOT / "codex_导出状态.json"

_COMPAT_SCHEMA_LOCK_KEY = "turb-compat-schema-init"
_COMPAT_SCHEMA_READY_KEYS = {"operation": ""}

from core.storage.registration.jobs_repository import (  # noqa: F401, E402
    JOB_PROGRESS_STAGES,
    _JOB_PROGRESS_KEYS,
    _JOB_PROGRESS_STATES,
)


def _registration_now() -> str:
    """Return timezone-aware UTC timestamps for registration progress records."""
    return _now_utc()


def _ensure_storage() -> None:
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    _LOG_DIR.mkdir(parents=True, exist_ok=True)


def _read_json(path: Path, default: Any) -> Any:
    """从 PostgreSQL 读取集合。PG 不可用时直接抛错，不回退兼容文件。

    回退看起来更"健壮"，实际是让两份副本悄悄分叉——读到旧文件、写回 PG，
    中间的变更就没了。宁可响亮失败。
    """
    _ensure_storage()
    collection = _collection_name(path)
    found, payload = postgres_store.load_collection(collection)
    if found:
        return payload
    # PG 里还没有这个集合：用兼容文件做一次性种子。迁移完成后此路径会移除。
    if not path.exists():
        return default
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default
    postgres_store.save_collection(collection, payload)
    return payload


def _write_json(path: Path, data: Any) -> None:
    _ensure_storage()
    postgres_store.save_collection(_collection_name(path), data)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    tmp.replace(path)


def _collection_name(path: Path) -> str:
    try:
        return path.resolve().relative_to(_PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        return path.name


# ============================================================
# 表接缝：_load_X / _save_X 仅保留兼容 façade；业务写入直接走 record_store
#
# 保留"整表 list[dict] 进出"的形状，是为了让导出和迁移期旧测试可读；它们不再
# 是普通业务写入口。真正需要行级语义的地方（抢占、热点单字段更新、跨表事务）
# 直接调用 record_store，避免旧快照重新覆盖当前行。
# ============================================================

def _load_table(spec) -> list[dict]:
    return record_store.list_rows(spec, order_by="id")


from core.storage.legacy_snapshots import (
    _row_signature,
    _sync_table,
)


from core.storage.legacy_domain_exports import *  # noqa: F401, F403, E402


def _sync_generic_api_email_txt(rows: list[dict]) -> None:
    available_rows = [r for r in rows if r.get("status") == "available"]
    lines = [_generic_api_email_line(r) for r in sorted(available_rows, key=lambda x: int(x.get("id") or 0))]
    _GENERIC_API_EMAIL_TXT.write_text(("\n".join(lines) + ("\n" if lines else "")), encoding="utf-8")


def _load_outlook() -> list[dict]:
    return _load_table(record_store.OUTLOOK_POOL)


def _save_outlook(rows: list[dict]) -> None:
    """仅兼容旧测试/迁移；现有行没有版本时拒绝快照覆盖。"""
    _sync_table(record_store.OUTLOOK_POOL, rows)


def _load_generic_api_emails() -> list[dict]:
    return _load_table(record_store.GENERIC_API_POOL)


def _export_generic_api_emails() -> None:
    rows = _load_generic_api_emails()
    for row in rows:
        row["copy_line"] = _generic_api_email_line(row)
    _write_json(_GENERIC_API_EMAIL_JSON, rows)
    _sync_generic_api_email_txt(rows)


def _save_generic_api_emails(rows: list[dict]) -> None:
    """仅兼容旧测试/迁移；现有行没有版本时拒绝快照覆盖。"""
    _sync_table(record_store.GENERIC_API_POOL, rows)
    compat_export.schedule("generic_api_emails")


def _load_accounts() -> list[dict]:
    return _load_table(record_store.ACCOUNTS)


def _save_accounts(rows: list[dict]) -> None:
    """仅兼容旧测试/迁移；现有行没有版本时拒绝快照覆盖。"""
    _sync_table(record_store.ACCOUNTS, rows)


def _load_jobs() -> list[dict]:
    return _load_table(record_store.JOBS)


def _save_jobs(rows: list[dict]) -> None:
    """仅兼容旧测试/迁移；现有行没有版本时拒绝快照覆盖。"""
    _sync_table(record_store.JOBS, rows)


compat_export.register("generic_api_emails", _export_generic_api_emails)


from core.storage.legacy_job_projection import (
    _ensure_compat_schema,
    _sync_operation_job,
    _ensure_registration_attempt_job,
)


def _patch_job(job_id: int, changes: dict) -> bool:
    changed = _patch_row_and_export(record_store.JOBS, job_id, changes, "jobs")
    if changed:
        _sync_operation_job(job_id)
    return changed


# ============================================================
# registered_accounts（已下沉至 core.storage.accounts，保留兼容重导出）
# ============================================================


# ============================================================
# outlook_pool
# ============================================================

# ============================================================
# outlook_pool / generic_api_pool（已下沉至 core.storage.email.pool_repository）
# ============================================================


# ============================================================
# Codex 授权账号（实现已下沉至 core.storage.codex.repository）
# ============================================================


# ============================================================
# registration_jobs（实现已下沉至 core.storage.registration.jobs_repository）
# ============================================================


# ============================================================
# Domain email pool（Cloudflare 域名邮箱跟踪）
# ============================================================

_DOMAIN_EMAIL_JSON = _DATA_DIR / "用于注册的域名邮箱.json"


def _load_domain_pool() -> list[dict]:
    return _load_table(record_store.DOMAIN_POOL)


def _export_domain_pool() -> None:
    rows = _load_domain_pool()
    _write_json(_DOMAIN_EMAIL_JSON, rows)


def _save_domain_pool(rows: list[dict]) -> None:
    _sync_table(record_store.DOMAIN_POOL, rows)
    compat_export.schedule("domain_emails")


# ============================================================
# iCloud Hide My Email pool（本地状态镜像）
# ============================================================

def _load_icloud_hide_pool() -> list[dict]:
    return _load_table(record_store.ICLOUD_HIDE_POOL)


def _save_icloud_hide_pool(rows: list[dict]) -> None:
    _sync_table(record_store.ICLOUD_HIDE_POOL, rows)


compat_export.register("domain_emails", _export_domain_pool)
