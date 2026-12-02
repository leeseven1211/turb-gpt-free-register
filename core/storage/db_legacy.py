# -*- coding: utf-8 -*-
"""
业务数据持久化层。

配置 DATABASE_URL 后，PostgreSQL 是业务数据的唯一事实来源。

兼容导出仅保留仍有外部消费者的通用 API 邮箱和域名邮箱产物；
账号、注册任务、Codex 凭证、Outlook 和 iCloud 邮箱池均只通过行级表读写。
"""
import hashlib
import json
import logging
import time
import uuid
from contextlib import nullcontext
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping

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
from core.operations import run_log as task_run_log
from core.runtime.paths import compatibility_data_root, task_log_root

logger = logging.getLogger(__name__)

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_DATA_DIR = compatibility_data_root(_PROJECT_ROOT)
_LEGACY_DATA_DIR = _PROJECT_ROOT / "data"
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


def _row_signature(row: dict) -> str:
    """用于判断一行是否变化。派生字段不参与，避免它自己触发一次写。"""
    return json.dumps(
        {k: v for k, v in row.items() if k != "copy_line"},
        ensure_ascii=False, sort_keys=True, default=str,
    )


def _sync_table(spec, rows: list[dict], *, conn=None) -> None:
    """兼容接缝：逐行应用显式 payload，绝不把它当成全表快照。

    正常业务写入口不应调用本函数；它只为迁移期私有 façade 和旧测试保留。旧实现
    会先读整表、用全量快照覆盖字段，并删除快照中缺失的当前行，这两种行为都会把
    并发新增或更新抹掉。现在只处理调用者明确给出的行，不扫描、不删除；带有
    ``__record_version`` 的旧快照还会经过 ``xmin`` 乐观校验。没有版本的现有行
    也拒绝覆盖（相同行则 no-op），任何冲突都抛出 ``SnapshotConflictError``，不能
    让上层把“没有写入”误报成成功。
    """

    def _apply(active) -> None:
        for row in rows:
            payload = dict(row or {})
            rid = payload.pop("id", None)
            version = payload.pop("__record_version", None)
            if rid is None:
                new_id = record_store.insert_row(spec, payload, conn=active)
                row["id"] = new_id
                continue
            rid = int(rid)
            if version is not None:
                applied = record_store.patch_row_if_version(
                    spec, rid, payload, str(version), conn=active,
                )
                if not applied:
                    raise SnapshotConflictError(
                        f"{spec.name}#{rid} 的兼容快照版本已变化，拒绝覆盖"
                    )
                continue
            existing = record_store.get_row(spec, rid, conn=active)
            if existing is None:
                record_store.insert_row(spec, {**payload, "id": rid}, conn=active)
            elif _row_signature(existing) != _row_signature({**payload, "id": rid}):
                # 没有 xmin 就无法区分“调用方有意修改的字段”和“旧快照里的
                # 陈旧字段”。宁可显式拒绝，也不能把整个旧快照重新 patch 回去。
                raise SnapshotConflictError(
                    f"{spec.name}#{rid} 缺少快照版本，拒绝覆盖现有行"
                )

    if conn is not None:
        _apply(conn)
        return
    with record_store.transaction() as own:
        _apply(own)


def _next_id(items: list[dict]) -> int:
    ids = [int(item.get("id") or 0) for item in items]
    return (max(ids) if ids else 0) + 1


from core.storage.email.pool_repository import (  # noqa: F401
    _generic_api_email_line,
    _outlook_line,
)


from core.storage.accounts.repository import (  # noqa: F401
    _account_line,
    _account_matches_plan_filter,
    _account_password,
    _decorate_account,
    decorate_account,
)


from core.storage.email.pool_repository import _registered_email_line  # noqa: F401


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


def _ensure_compat_schema(name: str, initializer) -> None:
    """Initialize one compatibility schema once per process/schema, safely."""
    ready_key = f"{postgres_store.database_url()}::{postgres_store.schema_name()}"
    with _LOCK:
        if _COMPAT_SCHEMA_READY_KEYS.get(name) == ready_key:
            return
    # The local flag avoids taking a database lock on every projection write. The
    # transaction-level lock is only needed while each worker initializes its own
    # view of the shared, additive compatibility schema.
    with record_store.transaction() as conn:
        record_store.advisory_xact_lock(conn, _COMPAT_SCHEMA_LOCK_KEY)
        with _LOCK:
            if _COMPAT_SCHEMA_READY_KEYS.get(name) == ready_key:
                return
        initializer()
        with _LOCK:
            _COMPAT_SCHEMA_READY_KEYS[name] = ready_key


def _sync_operation_job(job_id: int) -> None:
    """迁移期兼容桥：旧注册执行写入后，立即刷新统一任务投影。

    旧表仍是回滚落点，因此投影异常不能反过来覆盖或删除旧数据；异常会完整记录，
    `migrate_unified_task_center.py --apply` 可随时幂等修复。
    """
    try:
        from core import operation_task_store

        _ensure_compat_schema("operation", operation_task_store.init)
        operation_task_store.sync_registration_job(int(job_id))
    except Exception:
        logger.exception("同步统一任务中心失败：registration_job_id=%s", job_id)


def _ensure_registration_attempt_job(row: dict) -> None:
    """Create/link the durable Attempt before the compatibility projection.

    ``registration_jobs`` remains the legacy execution row, but every new job and
    retry must carry an explicit Attempt link.  Failures here are surfaced to the
    caller: silently creating an unlinked execution would make recovery unsafe.
    """
    from core.storage import registration

    job_data = row.get("data") if isinstance(row.get("data"), dict) else {}
    attempt_data = job_data
    snapshot = job_data.get("config_snapshot")
    if (row.get("parent_job_id") and isinstance(snapshot, dict)
            and snapshot.get("registration_driver") == "roxy"
            and "retry_proxy_country_override" in snapshot):
        # 显式换国家只属于这次子任务；其 Run 保留完整快照，原 Attempt
        # 仍保存最初的注册配置，其他元数据继续按既有规则合并。
        attempt_data = {key: value for key, value in job_data.items() if key != "config_snapshot"}
    attempt = registration.ensure_attempt_for_job(int(row["id"]), data=attempt_data)
    attempt_id = int(attempt["id"])
    row["attempt_id"] = attempt_id
    record_store.patch_row(record_store.JOBS, int(row["id"]), {"attempt_id": attempt_id})
    # A legacy job is still one concrete execution.  Persist its Run #1 at the
    # same compatibility boundary; retries receive another Run under this Attempt.
    registration.start_run(
        attempt_id,
        job_id=int(row["id"]),
        action_type=str(row.get("job_type") or "registration"),
        execution_id=row.get("execution_id"),
        worker_pid=row.get("worker_pid"),
        data=job_data,
    )


def _patch_job(job_id: int, changes: dict) -> bool:
    changed = _patch_row_and_export(record_store.JOBS, job_id, changes, "jobs")
    if changed:
        _sync_operation_job(job_id)
    return changed


def _save_together(*pairs) -> None:
    """仅兼容显式快照调用；普通业务写入不再使用此 helper。"""
    with record_store.transaction() as conn:
        for spec, rows, _kind in pairs:
            _sync_table(spec, rows, conn=conn)
    for _spec, _rows, kind in pairs:
        if kind and kind not in {"accounts", "jobs", "outlook", "icloud_hide_emails"}:
            compat_export.schedule(kind)


from core.storage.email.pool_repository import (  # noqa: F401
    _decorate_generic_api_email,
    _decorate_outlook,
)


def _get_conn() -> None:
    """兼容旧入口：初始化文件存储目录。"""
    _ensure_storage()
    return None


def _row_to_dict(row: dict | None) -> dict | None:
    return dict(row) if row is not None else None


# ============================================================
# registered_accounts（已下沉至 core.storage.accounts，保留兼容重导出）
# ============================================================

from core.storage.accounts.lifecycle import (  # noqa: F401
    _deactivation_mail_precedes_restoration,
    _locked_account_by_id,
    account_is_deactivated,
    claim_account_email_change,
    finish_account_email_change,
    mark_account_deactivated,
    mark_account_email_change_running,
    mark_codex_account_deactivated,
    restore_account_after_deactivation,
    update_account_deactivation_mail,
    update_account_liveness,
)
from core.storage.accounts.repository import (  # noqa: F401
    RegistrationProxyBackfillPage,
    _account_extra,
    _account_matches_query,
    _backfill_account_registration_proxy_context,
    _filtered_decorated_accounts,
    _mutate_account_extra,
    _parse_iso_dt,
    archive_account,
    archive_accounts,
    backfill_account_registration_proxy_context,
    backfill_account_registration_proxy_context_page,
    clear_account_totp_pending,
    count_accounts,
    delete_account,
    delete_accounts,
    get_account,
    get_account_by_email,
    get_account_chatgpt_session,
    insert_account,
    list_account_plan_check_statuses,
    list_accounts,
    list_accounts_page,
    mark_account_totp_disabled_for_rotation,
    set_accounts_email_invalid,
    stage_account_totp_secret,
    sync_account_token_metadata,
    update_account_codex_operation_state,
    update_account_codex_status,
    update_account_email_verification_checkpoint,
    update_account_login_password,
    update_account_note,
    update_account_password_capability,
    update_account_plan_check,
    update_account_registration_proxy,
    update_account_roxy_profile,
    update_account_roxy_profile_window_name,
    update_account_session,
    update_account_token_metadata,
    update_account_totp_secret,
    update_account_twofa_status,
    update_accounts_note,
)
from core.storage.accounts.stage_claims import (  # noqa: F401
    _claim_account_stage,
    _mark_account_stage_running,
    _stage_claim_guard,
    claim_account_extract,
    claim_account_live_check,
    claim_account_plan_check,
    mark_account_extract_running,
    mark_account_live_check_running,
    mark_account_plan_check_running,
    mark_account_plan_check_skipped,
    mark_extract_link_type_failed,
    recover_interrupted_extract_links,
    recover_interrupted_live_checks,
    recover_interrupted_plan_checks,
    update_account_extract,
)

# ============================================================
# outlook_pool
# ============================================================

# ============================================================
# outlook_pool / generic_api_pool（已下沉至 core.storage.email.pool_repository）
# ============================================================

from core.storage.email.pool_repository import (  # noqa: F401
    _POOL_EXPORT_KINDS,
    _delete_pool_email,
    _pool_row_by_email,
    _pool_summary,
    _release_pool_email,
    claim_next_generic_api_email,
    claim_next_outlook,
    delete_generic_api_email,
    delete_outlook,
    delete_pool_emails,
    email_pool_secret,
    generic_api_email_pool_summary,
    get_generic_api_email_by_email,
    get_outlook_by_email,
    import_generic_api_emails,
    import_outlook_accounts,
    import_registered_email_accounts,
    list_generic_api_email_pool,
    list_outlook_pool,
    outlook_pool_summary,
    release_generic_api_email,
    release_outlook,
    release_unconsumed_generic_api_email,
    release_unconsumed_outlook,
)


# ============================================================
# Codex 授权账号（实现已下沉至 core.storage.codex.repository）
# ============================================================

from core.storage.codex.repository import (  # noqa: F401, E402
    _CODEX_PLANS,
    _CODEX_STATE_FIELDS,
    _codex_identity,
    _codex_identity_lock_key,
    _codex_is_shared_workspace,
    _codex_payload,
    _codex_public_row,
    _codex_row,
    _increment_codex_state,
    _load_codex_export_state,
    _patch_codex,
    _save_codex_export_state,
    _sync_codex_credentials_collection,
    _upsert_codex_credential_record,
    _validate_codex_filename,
    archive_codex,
    codex_accounts_summary,
    delete_codex_credential,
    list_codex_accounts,
    mark_codex_exported,
    mark_codex_oauth_refresh,
    mark_codex_sub2_sync_error,
    mark_codex_sub2_uploaded,
    read_codex_credential,
    reset_codex_exported,
    save_codex_credential_record,
    write_codex_credential,
)


# ============================================================
# registration_jobs（实现已下沉至 core.storage.registration.jobs_repository）
# ============================================================

from core.storage.registration.jobs_repository import (  # noqa: F401, E402
    _cancel_queued_registration_runs,
    _new_job_row,
    begin_job_route_attempt,
    cancel_pending_jobs,
    claim_job_for_execution,
    claim_registration_batch_email,
    count_registration_jobs_by_batch_email,
    create_job,
    create_retry_job,
    delete_job,
    delete_jobs,
    finish_job_progress,
    get_accounts_for_jobs,
    get_job,
    get_latest_registration_job_for_account,
    get_successful_retries_for_jobs,
    get_successful_retry_for_job,
    list_jobs,
    record_job_otp_evidence,
    recover_interrupted_registration_jobs,
    transition_job_status,
    update_job,
    update_job_progress,
)


# ============================================================
# 迁移与路径
# ============================================================




def db_path() -> Path:
    """兼容旧名称，返回当前文件存储目录。"""
    return _DATA_DIR


def storage_paths() -> dict:
    return {
        "logs_dir": str(_LOG_DIR),
    }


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


from core.storage.email.pool_repository import (  # noqa: F401
    _find_domain_email,
    claim_next_domain_email,
    delete_domain_email,
    domain_email_pool_summary,
    get_domain_email_by_email,
    list_domain_email_pool,
    release_domain_email,
    release_unconsumed_domain_email,
)


# ============================================================
# iCloud Hide My Email pool（本地状态镜像）
# ============================================================

def _load_icloud_hide_pool() -> list[dict]:
    return _load_table(record_store.ICLOUD_HIDE_POOL)


def _save_icloud_hide_pool(rows: list[dict]) -> None:
    _sync_table(record_store.ICLOUD_HIDE_POOL, rows)


from core.storage.email.pool_repository import (  # noqa: F401
    _find_icloud_hide_email,
    claim_next_icloud_hide_email,
    delete_icloud_hide_email,
    get_icloud_hide_email_by_email,
    icloud_hide_email_pool_summary,
    icloud_hide_email_pool_summary_by_account,
    list_icloud_hide_email_pool,
    release_icloud_hide_email,
    release_unconsumed_icloud_hide_email,
    sync_icloud_hide_aliases,
)


compat_export.register("domain_emails", _export_domain_pool)
