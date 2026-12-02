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

JOB_PROGRESS_STAGES = (
    ("network", "分配网络"),
    ("email", "准备邮箱"),
    ("browser", "启动浏览器"),
    ("page", "打开注册页"),
    ("submit_email", "提交邮箱"),
    ("auth_redirect", "认证跳转"),
    ("login_password", "账号密码"),
    ("email_otp", "邮箱验证码"),
    ("profile", "填写资料"),
    ("token", "获取 Token"),
    ("codex", "Codex 授权"),
    ("twofa", "设置 2FA"),
    ("plan_check", "查套餐"),
    ("complete", "完成"),
)
_JOB_PROGRESS_KEYS = tuple(key for key, _label in JOB_PROGRESS_STAGES)
_JOB_PROGRESS_STATES = {"pending", "running", "success", "failed", "skipped", "stopped"}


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
# registration_jobs
# ============================================================

def _new_job_row(
    *,
    email_source: str,
    job_type: str = "registration",
    parent_job_id: int | None = None,
    root_job_id: int | None = None,
    retry_attempt: int = 0,
    retry_action: str | None = None,
    email: str | None = None,
    account_id: int | None = None,
    batch_id: str | None = None,
    batch_index: int | None = None,
    batch_size: int | None = None,
    batch_workers: int | None = None,
    data: dict | None = None,
) -> dict:
    job_uuid = str(uuid.uuid4())
    log_file = task_run_log.build_path(
        task_uuid=job_uuid,
        run_no=max(1, int(retry_attempt or 0) + 1),
        run_uuid=job_uuid,
    )
    task_run_log.resolve_path(log_file, for_write=True).parent.mkdir(parents=True, exist_ok=True)
    return {
        "job_uuid": job_uuid,
        "job_type": job_type,
        "parent_job_id": parent_job_id,
        "root_job_id": root_job_id,
        "retry_attempt": int(retry_attempt or 0),
        "retry_action": retry_action,
        "email_source": email_source,
        "batch_id": str(batch_id or job_uuid),
        "batch_index": int(batch_index or 1),
        "batch_size": int(batch_size or 1),
        "batch_workers": int(batch_workers or 1),
        "email": email,
        "status": "pending",
        "error_message": None,
        "log_file": log_file,
        "started_at": None,
        "completed_at": None,
        "account_id": account_id,
        "progress_stage": None,
        "progress_updated_at": None,
        "progress_steps": {},
        "data": dict(data or {}),
        "proxy_provider": None,
        "proxy_status": None,
        "proxy_endpoint": None,
        "proxy_exit_ip": None,
        "proxy_region": None,
        "proxy_acquired_at": None,
        "proxy_expires_at": None,
        "created_at": _now_utc(),
    }


def create_job(
    email_source: str,
    *,
    batch_id: str | None = None,
    batch_index: int | None = None,
    batch_size: int | None = None,
    batch_workers: int | None = None,
    data: dict | None = None,
) -> dict:
    """创建一个首次执行的 pending 注册任务。"""
    from core.storage import registration

    registration.init()
    row = _new_job_row(
        email_source=email_source,
        batch_id=batch_id,
        batch_index=batch_index,
        batch_size=batch_size,
        batch_workers=batch_workers,
        data=data,
    )
    with record_store.transaction() as conn:
        row["id"] = record_store.insert_row(record_store.JOBS, row, conn=conn)
    _ensure_registration_attempt_job(row)
    _sync_operation_job(int(row["id"]))
    return dict(row)


def create_retry_job(
    source_job_id: int,
    *,
    job_type: str,
    email_source: str,
    email: str | None = None,
    account_id: int | None = None,
    batch_id: str | None = None,
    batch_index: int | None = None,
    batch_size: int | None = None,
    batch_workers: int | None = None,
    data: dict | None = None,
) -> tuple[dict, bool]:
    """原子创建重试子任务；同一任务链已有活跃任务时直接复用。"""
    from core.storage import registration

    registration.init()
    source_id = int(source_job_id)
    row: dict | None = None
    with record_store.transaction() as conn:
        source = record_store.get_row(record_store.JOBS, source_id, conn=conn)
        if source is None:
            raise LookupError("任务不存在")
        root_id = int(source.get("root_job_id") or source_id)

        # 只有 retry 创建者需要串行化；事务级 advisory lock 跨进程有效，且不会
        # 把所有任务写入都退化为一个全局锁。拿锁后必须重新读取 source/active，
        # 因为等待期间另一个进程可能已经创建了子任务。
        record_store.advisory_xact_lock(conn, f"registration-retry:{root_id}")
        source = record_store.get_row(record_store.JOBS, source_id, conn=conn)
        if source is None:
            raise LookupError("任务不存在")
        if source.get("status") not in (
            "success", "failed", "partial_success", "stopped", "cancelled", "interrupted",
            "request_unknown", "manual_reconcile",
        ):
            raise ValueError(f"当前状态不支持重试：{source.get('status')}")

        active_states = ("pending", "running", "stopping")
        placeholders = ", ".join("%s" for _ in active_states)
        active_rows = record_store.list_rows(
            record_store.JOBS,
            where=f'id <> %s AND "root_job_id" = %s AND "status" IN ({placeholders})',
            params=(source_id, root_id, *active_states),
            order_by="id",
            limit=1,
            conn=conn,
        )
        active = active_rows[0] if active_rows else None
        if active is not None:
            if active.get("job_type", "registration") != job_type:
                raise ValueError(f"已有其他类型重试任务 #{active.get('id')} 在排队或运行中")
            return dict(active), False

        history_rows = record_store.list_rows(
            record_store.JOBS,
            where='id = %s OR "root_job_id" = %s',
            params=(root_id, root_id),
            order_by="id",
            conn=conn,
        )
        attempts = []
        for item in history_rows:
            try:
                attempts.append(int(item.get("retry_attempt") or 0))
            except (TypeError, ValueError):
                continue
        row = _new_job_row(
            email_source=email_source,
            job_type=job_type,
            parent_job_id=source_id,
            root_job_id=root_id,
            retry_attempt=(max(attempts) if attempts else 0) + 1,
            retry_action={
                "codex_retry": "codex",
                "twofa_retry": "twofa",
                "registration_resume": "registration_resume",
            }.get(job_type, "registration"),
            email=email,
            account_id=account_id,
            batch_id=batch_id,
            batch_index=batch_index,
            batch_size=batch_size,
            batch_workers=batch_workers,
            data=data,
        )
        row["id"] = record_store.insert_row(record_store.JOBS, row, conn=conn)

    _ensure_registration_attempt_job(row)
    _sync_operation_job(int(row["id"]))
    return dict(row), True


def update_job(
    job_id: int,
    *,
    status: str | None = None,
    email: str | None = None,
    error: str | None = None,
    started_at: str | None = None,
    completed_at: str | None = None,
    account_id: int | None = None,
    proxy_provider: str | None = None,
    proxy_status: str | None = None,
    proxy_endpoint: str | None = None,
    proxy_exit_ip: str | None = None,
    proxy_region: str | None = None,
    proxy_acquired_at: str | None = None,
    proxy_expires_at: str | None = None,
) -> None:
    changes = {
        key: value
        for key, value in {
            "status": status,
            "email": email,
            "error_message": error,
            "started_at": started_at,
            "completed_at": completed_at,
            "account_id": account_id,
            "proxy_provider": proxy_provider,
            "proxy_status": proxy_status,
            "proxy_endpoint": proxy_endpoint,
            "proxy_exit_ip": proxy_exit_ip,
            "proxy_region": proxy_region,
            "proxy_acquired_at": proxy_acquired_at,
            "proxy_expires_at": proxy_expires_at,
        }.items()
        if value is not None
    }
    if changes:
        # 任务状态和进度由多个线程同时更新，不能再用全量快照写回；否则停止请求
        # 可能刚写入 stopping，就被另一个线程的旧快照覆盖回 running。
        _patch_job(job_id, changes)


def _cancel_queued_registration_runs(conn, job_ids: Iterable[int], *, completed_at: str, error_message: str) -> None:
    """在取消 Job 的事务内收口尚未开始的 RegistrationRun。"""
    ids = [int(job_id) for job_id in job_ids]
    if not ids:
        return
    with conn.cursor() as cur:
        cur.execute(
            f"""
            UPDATE {postgres_store.qualified('registration_runs')}
               SET status='cancelled', completed_at=%s, heartbeat_at=%s,
                   error_message=%s
             WHERE job_id = ANY(%s) AND status='queued'
            """,
            (completed_at, completed_at, error_message, ids),
        )


def transition_job_status(
    job_id: int,
    from_statuses: tuple[str, ...] | list[str] | set[str],
    to_status: str,
    **changes,
) -> bool:
    """只在当前状态仍属于 from_statuses 时完成一次状态转换。"""
    allowed = tuple(str(item) for item in from_statuses if str(item))
    if not allowed:
        return False
    placeholders = ", ".join("%s" for _ in allowed)
    changes = dict(changes)
    changes["status"] = str(to_status)
    pending_cancel = to_status == "cancelled" and set(allowed) == {"pending"}
    if pending_cancel:
        completed_at = changes.get("completed_at") or _registration_now()
        changes["completed_at"] = completed_at
        with record_store.transaction() as conn:
            changed = record_store.claim_row(
                record_store.JOBS,
                int(job_id),
                changes=changes,
                guard=f'"status" IN ({placeholders})',
                guard_params=allowed,
                conn=conn,
            )
            if changed:
                _cancel_queued_registration_runs(
                    conn, (job_id,), completed_at=completed_at,
                    error_message=str(changes.get("error_message") or "用户手动取消"),
                )
    else:
        changed = record_store.claim_row(
            record_store.JOBS,
            int(job_id),
            changes=changes,
            guard=f'"status" IN ({placeholders})',
            guard_params=allowed,
        )
    if changed:
        _sync_operation_job(job_id)
    return changed


def claim_job_for_execution(
    job_id: int, *, started_at: str | None = None,
    execution_id: str | None = None, conn=None,
) -> bool:
    """原子领取排队任务；准入调用在同一事务中写入执行身份。"""
    if conn is not None:
        changes = {"status": "running", "started_at": started_at or _registration_now()}
        if execution_id is not None:
            changes["execution_id"] = str(execution_id)
        # 准入锁内不能再开连接同步投影；获准 worker 启动后统一刷新读模型。
        return record_store.claim_row(
            record_store.JOBS, int(job_id), changes=changes,
            guard='"status" = %s', guard_params=("pending",), conn=conn,
        )
    return transition_job_status(
        job_id,
        ("pending",),
        "running",
        started_at=started_at or _registration_now(),
        **({"execution_id": str(execution_id)} if execution_id is not None else {}),
    )


def cancel_pending_jobs(*, batch_id: str | None = None) -> int:
    """一次性取消排队任务；可限定到某个批次。"""
    where = '"status" = %s'
    params: list[Any] = ["pending"]
    if batch_id:
        where += ' AND "batch_id" = %s'
        params.append(str(batch_id))
    completed_at = _registration_now()
    error_message = "用户手动取消"
    with record_store.transaction() as conn:
        cancelled_rows = record_store.patch_rows_where_returning(
            record_store.JOBS,
            changes={
                "status": "cancelled",
                "completed_at": completed_at,
                "error_message": error_message,
            },
            where=where,
            params=params,
            conn=conn,
        )
        _cancel_queued_registration_runs(
            conn, (row["id"] for row in cancelled_rows),
            completed_at=completed_at, error_message=error_message,
        )
    for row in cancelled_rows:
        _sync_operation_job(int(row["id"]))
    return len(cancelled_rows)


def update_job_progress(
    job_id: int,
    stage: str,
    state: str = "running",
    detail: str | None = None,
    *,
    route_attempt_no: int | None = None,
    step_instance_id: str | None = None,
    operation_run_id: int | None = None,
) -> None:
    """记录明确的阶段转换；后续步骤开始不能代替前置步骤的成功证据。"""
    stage = str(stage or "").strip()
    state = str(state or "running").strip().lower()
    if not stage or len(stage) > 80 or not all(char.isalnum() or char in "_-" for char in stage):
        raise ValueError(f"无效任务阶段: {stage}")
    if state not in _JOB_PROGRESS_STATES:
        raise ValueError(f"未知阶段状态: {state}")

    with _LOCK:
        row = record_store.get_row(record_store.JOBS, int(job_id))
        if row is None:
            return
        now = _registration_now()
        steps = row.get("progress_steps")
        if not isinstance(steps, dict):
            steps = {}

        current_route_no = max(1, int(row.get("route_attempt_no") or 1))
        event_route_no = max(1, int(route_attempt_no or current_route_no))
        # 回调若明确携带旧线路上下文，只记录事实，不得把旧阶段写回
        # 当前 progress_steps。这样晚到回调不会覆盖当前线路卡片。
        if route_attempt_no is not None and event_route_no != current_route_no:
            transition_id = uuid.uuid4().hex
            task_run_log.append(
                row.get("log_file"), level="ERROR" if state == "failed" else "INFO",
                message=detail or f"任务阶段：{stage} · {state}", task_id=int(job_id),
                stage=stage, event_type=f"stage.{state}", event_uuid=transition_id,
                source_system="registration_progress_events", fields={
                    "step_state": state, "route_attempt_no": event_route_no,
                    "step_instance_id": str(step_instance_id or transition_id),
                    "operation_run_id": operation_run_id,
                }, created_at=now,
            )
            return
        route_attempt_no = event_route_no
        item = steps.get(stage)
        if not isinstance(item, dict):
            item = {}
        transitions = list(item.get("transitions") or [])
        if not transitions and item.get("transition_id"):
            transitions.append({key: value for key, value in item.items() if key not in {"occurrences", "transitions"}})
        terminal_states = {"success", "failed", "skipped", "stopped"}
        # 同一显式实例已经结束时，迟到的 running 只是审计事实，不能重新打开
        # 当前卡片。新的显式实例仍会正常走下面的 running 分支。
        late_terminal_running = (
            state == "running"
            and step_instance_id is not None
            and str(item.get("step_instance_id") or "") == str(step_instance_id)
            and int(item.get("route_attempt_no") or route_attempt_no) == route_attempt_no
            and item.get("state") in terminal_states
        )
        if late_terminal_running:
            transition_id = uuid.uuid4().hex
            audit_transition = {
                "state": state,
                "started_at": now,
                "occurred_at": now,
                "route_attempt_no": route_attempt_no,
                "step_instance_id": str(step_instance_id),
                "transition_id": transition_id,
                "evidence": "explicit",
            }
            if detail is not None:
                audit_transition["detail"] = str(detail)[:300]
            transitions.append(audit_transition)
            item["transitions"] = transitions
            steps[stage] = item
            _patch_job(job_id, {
                "progress_steps": steps,
                "progress_updated_at": now,
                "progress_contract_version": 2,
            })
            task_run_log.append(
                row.get("log_file"), level="INFO",
                message=detail or f"任务阶段：{stage} · {state}", task_id=int(job_id),
                stage=stage, event_type=f"stage.{state}", event_uuid=transition_id,
                source_system="registration_progress_events", fields={
                    "step_state": state,
                    "route_attempt_no": route_attempt_no,
                    "step_instance_id": str(step_instance_id),
                    "operation_run_id": operation_run_id,
                }, created_at=now,
            )
            return
        if state == "running" and (
            item.get("state") != "running"
            or int(item.get("route_attempt_no") or route_attempt_no) != route_attempt_no
        ):
            occurrences = item.get("occurrences")
            if not isinstance(occurrences, list):
                occurrences = []
            if item.get("started_at"):
                occurrences.append({
                    key: item.get(key)
                    for key in ("state", "started_at", "completed_at", "detail", "route_attempt_no")
                    if item.get(key) is not None
                })
            item = {
                "state": "running",
                "started_at": now,
                "route_attempt_no": route_attempt_no,
            }
            if occurrences:
                item["occurrences"] = occurrences[-20:]
        elif state in {"success", "failed", "skipped", "stopped"}:
            item["started_at"] = item.get("started_at") or now
            item["completed_at"] = now
            item["route_attempt_no"] = route_attempt_no
        item["state"] = state
        # 阶段开始时间保持不变，每条进度消息另存实际发生时间。
        item["occurred_at"] = now
        item["transition_id"] = uuid.uuid4().hex
        item["step_instance_id"] = str(step_instance_id or item["transition_id"])
        item["evidence"] = "explicit"
        if detail is not None:
            item["detail"] = str(detail)[:300]
        transitions.append({key: value for key, value in item.items() if key not in {"occurrences", "transitions"}})
        item["transitions"] = transitions
        steps[stage] = item
        changes = {
            "progress_steps": steps,
            "progress_stage": stage,
            "progress_updated_at": now,
            "progress_contract_version": 2,
        }
        if not row.get("route_attempt_no"):
            changes["route_attempt_no"] = route_attempt_no
        _patch_job(job_id, changes)
        task_run_log.set_current_stage(stage, task_id=int(job_id))
        task_run_log.append(
            row.get("log_file"), level="ERROR" if state == "failed" else "INFO",
            message=detail or f"任务阶段：{stage} · {state}", task_id=int(job_id),
            stage=stage, event_type=f"stage.{state}",
            event_uuid=item["transition_id"], source_system="registration_progress_events",
            fields={
                "step_state": state,
                "route_attempt_no": route_attempt_no,
                "step_instance_id": item["step_instance_id"],
                "operation_run_id": operation_run_id,
            },
            created_at=now,
        )


def begin_job_route_attempt(
    job_id: int,
    *,
    retry_kind: str,
    retry_reason: str | None = None,
) -> int:
    """Start another automatic route attempt without joining stage durations.

    A registration job can rebuild its browser/proxy and execute the same stages
    again.  Preserve the previous route as an immutable summary and clear the
    current-stage projection so the next route receives fresh timestamps.
    """
    with _LOCK:
        row = record_store.get_row(record_store.JOBS, int(job_id))
        if row is None:
            raise LookupError("任务不存在")
        now = _registration_now()
        current_no = max(1, int(row.get("route_attempt_no") or 1))
        steps = row.get("progress_steps")
        if not isinstance(steps, dict):
            steps = {}
        history = row.get("route_attempts")
        if not isinstance(history, list):
            history = []
        started_values = [
            str(item.get("started_at"))
            for item in steps.values()
            if isinstance(item, dict) and item.get("started_at")
        ]
        fallback_started = row.get("started_at")
        if isinstance(fallback_started, datetime):
            fallback_started = fallback_started.isoformat()
        history.append({
            "route_attempt_no": current_no,
            "status": "retried",
            "started_at": min(started_values) if started_values else fallback_started,
            "completed_at": now,
            "retry_kind": str(retry_kind or "automatic_retry")[:80],
            "retry_reason": str(retry_reason or "")[:300] or None,
            "progress_steps": steps,
        })
        next_no = current_no + 1
        _patch_job(job_id, {
            "route_attempt_no": next_no,
            "internal_retry_count": max(0, int(row.get("internal_retry_count") or 0)) + 1,
            "internal_retry_kind": str(retry_kind or "automatic_retry")[:80],
            "internal_retry_last_reason": str(retry_reason or "")[:300] or None,
            "route_attempts": history[-10:],
            "progress_steps": {},
            "progress_stage": None,
            "progress_updated_at": now,
        })
        return next_no


def record_job_otp_evidence(
    job_id: int,
    *,
    request_kind: str | None = None,
    ui_ack: str | None = None,
    detail: str | None = None,
    failure_code: str | None = None,
) -> None:
    """Append redacted OTP request/delivery evidence to one execution row."""
    with _LOCK:
        row = record_store.get_row(record_store.JOBS, int(job_id))
        if row is None:
            return
        events = row.get("otp_evidence")
        if not isinstance(events, list):
            events = []
        event = {
            "recorded_at": _registration_now(),
            "request_kind": str(request_kind or "")[:40] or None,
            "ui_ack": str(ui_ack or "")[:40] or None,
            "detail": str(detail or "")[:240] or None,
        }
        events.append({key: value for key, value in event.items() if value is not None})
        changes = {
            "otp_evidence": events[-20:],
            "otp_request_count": sum(1 for item in events if item.get("request_kind") in {"initial", "resend", "resume_login"}),
        }
        if failure_code:
            changes["otp_failure_code"] = str(failure_code)[:80]
        _patch_job(job_id, changes)


def finish_job_progress(
    job_id: int,
    *,
    success: bool,
    detail: str | None = None,
    failure_state: str = "failed",
) -> None:
    """收口任务进度：保留具体失败节点，并用“完成”节点展示任务总耗时。"""
    with _LOCK:
        row = record_store.get_row(record_store.JOBS, int(job_id))
        if row is None:
            return
        now = _registration_now()
        steps = row.get("progress_steps")
        if not isinstance(steps, dict):
            steps = {}
        current = str(row.get("progress_stage") or "email")
        if current not in _JOB_PROGRESS_KEYS and current not in steps:
            current = "email"

        overall_started_at = row.get("started_at") or row.get("created_at") or now
        work_stage_keys = tuple(key for key in dict.fromkeys((*_JOB_PROGRESS_KEYS, *steps)) if key != "complete")

        if success:
            for key in work_stage_keys:
                item = steps.get(key)
                if not isinstance(item, dict) or (item.get("state") in {None, "pending"} and not item.get("started_at")):
                    # 没有任何流程上报的节点就是没有执行，不能因为任务整体
                    # 成功/部分成功就在 UI 上伪装成“成功 0 秒”。
                    item = {
                        **(item if isinstance(item, dict) else {}),
                        "state": "skipped",
                        "detail": "该步骤未执行",
                        "evidence": "not_executed",
                        "transition_id": uuid.uuid4().hex,
                        "occurred_at": now,
                    }
                    steps[key] = item
                    continue
                # 已由具体流程上报的终态不能被任务级 success 覆盖；例如账号
                # 注册成功但 Codex 授权失败时，仍应保留失败节点供 UI 提示。
                if item.get("state") not in {"skipped", "success", "failed", "stopped"}:
                    item["state"] = "pending"
                    item["evidence"] = "unconfirmed"
                    item["detail"] = "任务已结束，缺少该步骤的完成记录"
                    item["transition_id"] = uuid.uuid4().hex
                    item["occurred_at"] = now
                    item["event_time_known"] = True
                steps[key] = item
        else:
            terminal_state = "stopped" if failure_state == "stopped" else "failed"
            # 套餐查询可能在 Codex 失败后继续成功。此时当前节点已经是 plan_check，
            # 不能把它误改成失败；优先保留流程中真正失败/停止的节点。
            failed_key = next((
                key for key in work_stage_keys
                if isinstance(steps.get(key), dict)
                and steps[key].get("state") in {"failed", "stopped"}
            ), None)
            target_key = failed_key or (current if current != "complete" else "email")
            item = steps.get(target_key)
            if not isinstance(item, dict):
                item = {"started_at": now}
            if item.get("state") not in {"failed", "stopped", "success", "skipped"}:
                item["state"] = terminal_state
                item["evidence"] = "last_activity"
                item["transition_id"] = uuid.uuid4().hex
                item["occurred_at"] = now
                item["completed_at"] = now
            if detail is not None and not item.get("detail"):
                item["detail"] = str(detail)[:300]
            steps[target_key] = item

            # 失败节点之后、又没有流程上报的步骤均未执行。显式补成 skipped，
            # 避免终态任务仍显示一串“待执行”的编号节点。
            target_index = work_stage_keys.index(target_key)
            for key in work_stage_keys[target_index + 1:]:
                later = steps.get(key)
                if isinstance(later, dict) and later.get("state") not in {None, "pending"}:
                    continue
                steps[key] = {
                    **(later if isinstance(later, dict) else {}),
                    "state": "skipped",
                    "detail": "前置步骤未完成，未执行",
                    "evidence": "not_executed",
                    "transition_id": uuid.uuid4().hex,
                    "occurred_at": now,
                }

        complete_state = "success" if success else ("stopped" if failure_state == "stopped" else "failed")
        complete_item = steps.get("complete")
        if not isinstance(complete_item, dict):
            complete_item = {}
        complete_item.update({
            "state": complete_state,
            "transition_id": uuid.uuid4().hex,
            "occurred_at": now,
            "evidence": "run_status",
            "started_at": overall_started_at,
            "completed_at": now,
            "detail": (
                "任务已完成"
                if success
                else str(detail or ("任务已停止" if complete_state == "stopped" else "任务失败"))[:300]
            ),
        })
        steps["complete"] = complete_item
        _patch_job(job_id, {
            "progress_stage": "complete",
            "progress_steps": steps,
            "progress_updated_at": now,
            "progress_contract_version": 2,
            **({"failure_stage": target_key} if not success else {}),
        })


def recover_interrupted_registration_jobs(
    *,
    excluded_account_ids: Iterable[int] | None = None,
    excluded_source_ids: Iterable[str | int] | None = None,
) -> int:
    """启动时把上个进程遗留的排队/运行任务收口为可重试中断状态。"""
    record_store.init()
    detail = "WebUI 进程重启导致任务中断；浏览器和接码资源将在启动恢复阶段回收，请重新执行任务"
    now = _registration_now()
    recovered_rows: list[dict] = []
    account_changed = False
    active_states = ("pending", "running", "stopping")
    placeholders = ", ".join("%s" for _ in active_states)
    excluded_accounts = sorted({int(item) for item in (excluded_account_ids or ())})
    excluded_sources = sorted({str(item).strip() for item in (excluded_source_ids or ()) if str(item).strip()})
    from core.operations.concurrency import active_execution_keys, admission_transaction
    where_parts = [f'"status" IN ({placeholders})']
    where_params: list[Any] = list(active_states)
    if excluded_accounts:
        where_parts.append('("account_id" IS NULL OR "account_id" <> ALL(%s))')
        where_params.append(excluded_accounts)
    # 恢复与新准入使用同一短事务锁，防止排除快照之后刚获准的任务被收口。
    with admission_transaction() as conn:
        active_keys = active_execution_keys(prefix="registration_job:", conn=conn)
        excluded_sources = sorted(set(excluded_sources) | {
            key.removeprefix("registration_job:") for key in active_keys
        })
        if excluded_sources:
            where_parts.append('"id"::text <> ALL(%s)')
            where_params.append(excluded_sources)
        rows = record_store.list_rows(
            record_store.JOBS,
            where=" AND ".join(where_parts),
            params=where_params,
            order_by="id",
            conn=conn,
        )
        for row in rows:
            current = str(row.get("progress_stage") or "email")
            if current not in _JOB_PROGRESS_KEYS and current not in (row.get("progress_steps") or {}):
                current = "email"
            steps = row.get("progress_steps")
            if not isinstance(steps, dict):
                steps = {}
            item = steps.get(current)
            if not isinstance(item, dict):
                item = {"started_at": row.get("started_at") or now}
            item.update({
                "state": "failed", "detail": detail[:300], "completed_at": now,
                "transition_id": uuid.uuid4().hex, "evidence": "recovery",
                "occurred_at": now,
            })
            steps[current] = item
            changes: dict[str, Any] = {
                # A process restart is not a business failure. Keep it as a
                # distinct terminal state so batch metrics and retry UX do not
                # blame the registration flow.
                "status": "interrupted",
                "error_message": detail,
                "completed_at": now,
                "progress_steps": steps,
                "progress_stage": current,
                "progress_updated_at": now,
                "progress_contract_version": 2,
                "failure_stage": current,
            }
            if row.get("proxy_status") in {"acquiring", "leased"}:
                changes["proxy_status"] = "interrupted"
            if not record_store.claim_row(
                record_store.JOBS,
                int(row["id"]),
                changes=changes,
                guard=f'"status" IN ({placeholders})',
                guard_params=active_states,
                conn=conn,
            ):
                # 另一个进程已经收口/领取了这行；不能把它的更新覆盖回旧状态。
                continue
            recovered_row = dict(row)
            recovered_row.update(changes)
            recovered_rows.append(recovered_row)

            if str(row.get("job_type") or "") == "codex_retry":
                email = str(row.get("email") or "").strip()
                account = record_store.get_row_by(
                    record_store.ACCOUNTS, "email", email, lower=True, conn=conn,
                ) if email else None
                if account is not None and str(account.get("codex_status") or "") == "retrying":
                    account_changed = record_store.claim_row(
                        record_store.ACCOUNTS,
                        int(account["id"]),
                        changes={
                            "codex_status": "failed",
                            "codex_error": "WebUI 进程重启导致 Codex OAuth 中断，请重新补跑",
                            "updated_at": now,
                        },
                        guard='"codex_status" = %s',
                        guard_params=("retrying",),
                        conn=conn,
                    ) or account_changed

    recovered = len(recovered_rows)
    for row in recovered_rows:
        _sync_operation_job(int(row["id"]))
        stage = str(row.get("progress_stage") or "interrupted")
        item = (row.get("progress_steps") or {}).get(stage) or {}
        task_run_log.append(
            row.get("log_file"), level="WARNING", message=detail,
            task_id=int(row["id"]), stage=stage, event_type="run.interrupted",
            event_uuid=item.get("transition_id"), source_system="registration_progress_events",
            fields={"evidence": "recovery", "step_state": "failed"}, created_at=now,
        )
    try:
        from core.storage import registration

        registration.recover_interrupted_runs(
            excluded_account_ids=excluded_accounts,
            excluded_source_ids=excluded_sources,
        )
    except Exception:
        logger.exception("恢复 RegistrationRun 失败")
    return recovered


def list_jobs(limit: int = 100) -> list[dict]:
    return record_store.list_rows(record_store.JOBS, order_by="id DESC", limit=max(1, int(limit)))


def get_job(job_id: int) -> dict | None:
    return record_store.get_row(record_store.JOBS, int(job_id))


def get_latest_registration_job_for_account(account_id: int) -> dict | None:
    """Find the newest registration execution that can be resumed for an account."""
    rows = record_store.list_rows(
        record_store.JOBS,
        where='"account_id" = %s AND "job_type" IN (%s, %s)',
        params=(int(account_id), "registration", "registration_resume"),
        order_by='"id" DESC',
        limit=1,
    )
    return rows[0] if rows else None


def count_registration_jobs_by_batch_email(batch_id: str, email: str) -> int:
    """统计一个批次里已经写入某邮箱的注册任务数。

    这一步用于兼容批次邮箱去重表上线前已经存在的任务：即使旧任务没有对应的
    claim 行，也不能再把同一个邮箱发给当前批次的新任务。
    """
    batch = str(batch_id or "").strip()
    address = str(email or "").strip().lower()
    if not batch or not address:
        return 0
    return record_store.count_rows(
        record_store.JOBS,
        where='"batch_id" = %s AND lower("email") = %s',
        params=(batch, address),
    )


def claim_registration_batch_email(
    batch_id: str,
    email: str,
    *,
    job_id: int | None = None,
    email_source: str | None = None,
) -> bool:
    """原子登记批次邮箱，返回该邮箱是否首次出现在此批次。

    领取失败后邮箱池仍可回收，但 claim 记录故意保留到批次结束，避免后续排队任务
    再拿到同一地址。claim_key 使用规范化邮箱，大小写差异也视为重复。
    """
    batch = str(batch_id or "").strip()
    address = str(email or "").strip().lower()
    if not batch or not address:
        return True

    claim_key = f"{batch}\x1f{address}"
    existing = record_store.get_row_by(
        record_store.REGISTRATION_BATCH_EMAIL_CLAIMS,
        "claim_key",
        claim_key,
    )
    if existing is not None:
        # iCloud HME 会在领取池记录的同一事务内先写 claim。随后服务层的
        # 通用登记调用应对同一 job 幂等，但不能让其他 job 复用该地址。
        return (
            job_id is not None
            and existing.get("job_id") is not None
            and int(existing["job_id"]) == int(job_id)
        )

    # 先检查历史 registration_jobs，覆盖该保护上线前已经产生的重复任务。
    if count_registration_jobs_by_batch_email(batch, address) > 0:
        return False

    claimed_at = _now()
    row_id = record_store.insert_row_if_absent(
        record_store.REGISTRATION_BATCH_EMAIL_CLAIMS,
        "claim_key",
        {
            "claim_key": claim_key,
            "batch_id": batch,
            "email": address,
            "job_id": int(job_id) if job_id is not None else None,
            "email_source": str(email_source or "").strip() or None,
            "claimed_at": claimed_at,
        },
    )
    return row_id is not None


def get_successful_retry_for_job(job_id: int) -> dict | None:
    """返回同一任务链中已成功的其他重试任务，用于保留原任务历史状态并阻止重复重试。

    条件下推到 SQL：get_retry_info 会对列表里每一条任务调用本函数，全表扫描
    在这里会退化成 N+1。root_job_id 上有索引。
    """
    source = record_store.get_row(record_store.JOBS, int(job_id))
    if source is None:
        return None
    root_id = int(source.get("root_job_id") or source.get("id") or 0)
    matches = record_store.list_rows(
        record_store.JOBS,
        where='"root_job_id" = %s AND "status" = %s AND id <> %s',
        params=(root_id, "success", int(job_id)),
        order_by="id DESC",
        limit=1,
    )
    return matches[0] if matches else None


def get_successful_retries_for_jobs(jobs: list[dict]) -> dict[int, dict]:
    """一次查询返回每条任务同链上的成功重试，供管理列表批量投影。"""
    rows = [row for row in (jobs or []) if row.get("id") is not None]
    if not rows:
        return {}
    roots = sorted({int(row.get("root_job_id") or row.get("id") or 0) for row in rows})
    successes = record_store.list_rows(
        record_store.JOBS,
        where='"root_job_id" = ANY(%s) AND "status" = %s',
        params=(roots, "success"),
        order_by="id DESC",
    )
    by_root: dict[int, list[dict]] = {}
    for success in successes:
        root_id = int(success.get("root_job_id") or success.get("id") or 0)
        by_root.setdefault(root_id, []).append(success)
    out: dict[int, dict] = {}
    for row in rows:
        job_id = int(row["id"])
        root_id = int(row.get("root_job_id") or job_id)
        match = next((item for item in by_root.get(root_id, []) if int(item.get("id") or 0) != job_id), None)
        if match is not None:
            out[job_id] = match
    return out


def get_accounts_for_jobs(
    jobs: list[dict], *, attempts_by_root: Mapping[int, dict] | None = None,
) -> dict[int, dict]:
    """先核验显式注册归属，再批量关联账号；查询次数不随任务数增长。"""
    rows = [row for row in (jobs or []) if row.get("id") is not None]
    if not rows:
        return {}
    from core.storage.registration.account_links import registration_account_link

    linked = [row for row in rows if row.get("attempt_id") is not None]
    roots = {int(row["id"]): row for row in rows}
    if linked:
        from core.storage import registration

        root_ids = sorted({int(row.get("root_job_id") or row["id"]) for row in linked})
        if attempts_by_root is None:
            attempts_by_root = registration.get_attempts_for_root_jobs(root_ids)
        missing_roots = [value for value in root_ids if value not in roots]
        if missing_roots:
            roots.update({int(row["id"]): row for row in record_store.list_rows(
                record_store.JOBS, where="id = ANY(%s)", params=(missing_roots,),
            )})
    identities = {}
    for row in rows:
        if row.get("attempt_id") is not None:
            root_id = int(row.get("root_job_id") or row["id"])
            identity = registration_account_link(row, roots.get(root_id), attempts_by_root.get(root_id))
            if identity is None or identity[1] is None:
                continue
        else:
            identity = (str(row.get("email") or "").strip().casefold(), row.get("account_id"))
        identities[int(row["id"])] = identity
    account_ids = sorted({int(value[1]) for value in identities.values() if value[1] is not None})
    emails = sorted({value[0] for value in identities.values() if value[0] and value[1] is None})
    fallback_batches = sorted({str(row.get("batch_id")) for row in rows
                               if str(row.get("batch_id") or "").strip() and int(row["id"]) in identities
                               and identities[int(row["id"])][1] is None})
    duplicate_emails = set()
    if fallback_batches and emails:
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"SELECT batch_id, lower(btrim(email)) FROM {postgres_store.qualified(record_store.JOBS.name)} "
                "WHERE batch_id = ANY(%s) AND lower(btrim(email)) = ANY(%s) "
                "GROUP BY batch_id, lower(btrim(email)) HAVING COUNT(*) > 1",
                (fallback_batches, emails),
            )
            duplicate_emails = {(row[0], row[1]) for row in cur.fetchall()}
    accounts: list[dict] = []
    # 列表重试投影只需要身份/凭据状态，不需要套餐响应原文；这些 JSONB
    # 字段单条约 5–15 KB，50 条任务就会多读几百 KB。
    data_exclude = (
        "plan_check_result_json",
        "plan_last_success_result_json",
        "plan_check_country_results",
        "account_promotions",
        "promotion_query_snapshot",
        "quota_windows",
    )
    if account_ids or emails:
        # 同一集合查询读取显式ID和邮箱候选；内存仍先采用ID命中，保留旧归属优先级。
        candidates = record_store.list_rows(
            record_store.ACCOUNTS,
            where="id = ANY(%s) OR lower(email) = ANY(%s)",
            params=(account_ids, emails),
            order_by="id DESC",
            data_exclude=data_exclude,
            exclude_columns=("chatgpt_session",),
        )
        explicit_ids = set(account_ids)
        accounts = [account for account in candidates if int(account["id"]) in explicit_ids]
        found_emails = {str(account.get("email") or "").strip().lower() for account in accounts}
        missing_emails = set(emails) - found_emails
        accounts.extend(account for account in candidates
                        if str(account.get("email") or "").lower() in missing_emails)
    decorated = [_decorate_account(account) for account in accounts]
    by_id = {int(account["id"]): account for account in decorated}
    by_email = {str(account.get("email") or "").strip().lower(): account for account in decorated}
    out: dict[int, dict] = {}
    for row in rows:
        identity = identities.get(int(row["id"]))
        if identity is None:
            continue
        email, account_id = identity
        if account_id is not None:
            account = by_id.get(int(account_id))
        elif (str(row.get("batch_id") or ""), email) not in duplicate_emails:
            account = by_email.get(email)
        else:
            account = None
        if account is not None and (not email or str(account.get("email") or "").strip().casefold() == email):
            out[int(row["id"])] = account
    return out


def delete_job(job_id: int, *, delete_log: bool = True, allow_running: bool = False) -> bool:
    """
    删除一个注册任务记录；默认同时删除该任务日志文件。返回是否删除到记录。
    默认不删除 running 任务，避免后台线程仍在执行但前端记录消失。
    """
    deleted, _skipped = delete_jobs(
        [job_id], delete_log=delete_log, allow_running=allow_running
    )
    return bool(deleted)


def delete_jobs(job_ids: list[int], *, delete_log: bool = True, allow_running: bool = False) -> tuple[list[dict], list[dict]]:
    """一条 SQL 批量删除任务；状态判断与删除原子完成。"""
    ids = {int(value) for value in (job_ids or [])}
    if not ids:
        return [], []
    where = "id = ANY(%s)"
    params: list[Any] = [sorted(ids)]
    if not allow_running:
        where += " AND COALESCE(status, '') NOT IN ('running', 'stopping')"
    rows = record_store.delete_rows_where_returning(
        record_store.JOBS,
        where=where,
        params=params,
    )
    seen = {int(row["id"]) for row in rows}
    missing = ids - seen
    current = {
        int(row["id"]): row
        for row in record_store.list_rows(
            record_store.JOBS,
            where="id = ANY(%s)",
            params=(sorted(missing),),
            order_by="id",
        )
    } if missing else {}
    skipped = [
        {
            "id": job_id,
            "reason": "运行中，不能删除" if current.get(job_id, {}).get("status") in {"running", "stopping"} else "任务不存在",
        }
        for job_id in sorted(missing)
    ]
    if rows:
        try:
            from core import operation_task_store

            operation_task_store.mark_registration_jobs_deleted(int(row["id"]) for row in rows)
        except Exception:
            logger.exception("标记统一任务来源已删除失败：job_ids=%s", sorted(seen))
    if delete_log:
        for row in rows:
            log_file = row.get("log_file")
            if not log_file:
                continue
            try:
                task_run_log.resolve_path(str(log_file)).unlink(missing_ok=True)
            except Exception:
                pass
    return rows, skipped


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
