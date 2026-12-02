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


def _outlook_line(row: dict) -> str:
    return "----".join([
        row.get("email") or "",
        row.get("password") or "",
        row.get("client_id") or "",
        row.get("refresh_token") or "",
    ])


def _generic_api_email_line(row: dict) -> str:
    return "----".join([
        row.get("email") or "",
        row.get("code_url") or "",
    ])


from core.storage.accounts.repository import (  # noqa: F401
    _account_line,
    _account_matches_plan_filter,
    _account_password,
    _decorate_account,
    decorate_account,
)


def _registered_email_line(row: dict) -> str:
    """生成注册成功邮箱素材行。"""
    return row.get("original_email_line") or row.get("email") or ""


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


def _decorate_outlook(row: dict, account_by_email: dict[str, dict] | None = None) -> dict:
    out = dict(row)
    out["copy_line"] = _outlook_line(out)
    account = None
    if account_by_email is not None:
        account = account_by_email.get((out.get("email") or "").lower())
    if account:
        out["registered_account_id"] = account.get("id")
        out["access_token"] = account.get("access_token")
        out["access_token_preview"] = (
            (account.get("access_token") or "")[:40] + "..."
            if account.get("access_token")
            else ""
        )
        out["account_copy_line"] = _account_line(account)
        out["totp_secret"] = account.get("totp_secret")
    return out


def _decorate_generic_api_email(row: dict, account_by_email: dict[str, dict] | None = None) -> dict:
    out = dict(row)
    out["copy_line"] = _generic_api_email_line(out)
    out["password"] = out.get("password") or ""
    out["client_id"] = out.get("client_id") or ""
    out["refresh_token"] = out.get("refresh_token") or ""
    account = None
    if account_by_email is not None:
        account = account_by_email.get((out.get("email") or "").lower())
    if account:
        out["registered_account_id"] = account.get("id")
        out["access_token"] = account.get("access_token")
        out["access_token_preview"] = (
            (account.get("access_token") or "")[:40] + "..."
            if account.get("access_token")
            else ""
        )
        out["account_copy_line"] = _account_line(account)
        out["totp_secret"] = account.get("totp_secret")
    return out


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

_POOL_EXPORT_KINDS = {
    record_store.GENERIC_API_POOL.name: "generic_api_emails",
    record_store.DOMAIN_POOL.name: "domain_emails",
}


def _pool_row_by_email(spec, email: str) -> dict | None:
    return record_store.get_row_by(spec, "email", str(email or "").strip(), lower=True)


def _release_pool_email(spec, email: str, *, status: str, note: str | None = None, extra: dict | None = None) -> bool:
    row = _pool_row_by_email(spec, email)
    if row is None:
        return False
    if row.get('status') == 'tombstone' or row.get('pool_deleted_at'):
        return False
    if row.get('status') == 'pending_sync':
        return False
    if status == "available" and str(row.get("status") or "").strip().lower() == "replaced":
        return False
    changes = dict(extra or {})
    changes["status"] = status
    changes["used_at"] = None if status == "available" else row.get("used_at") or _now()
    if note is not None:
        changes["note"] = note
    changed = record_store.patch_row(spec, int(row["id"]), changes)
    kind = _POOL_EXPORT_KINDS.get(spec.name)
    if changed and kind:
        compat_export.schedule(kind)
    return changed


def delete_pool_emails(source: str, emails: list[str]) -> dict:
    """批量删除同一来源的邮箱：一次事务、按邮箱排序取行锁，减少逐条提交开销。"""
    spec = _POOL_SOURCE_SPECS.get(str(source or "").strip())
    if spec is None:
        return {"deleted": [], "skipped": [{"email": item, "reason": "不支持的邮箱来源"} for item in emails]}
    normalized: list[str] = []
    seen: set[str] = set()
    for raw in emails:
        email = str(raw or "").strip()
        key = email.lower()
        if not email or key in seen:
            continue
        seen.add(key)
        normalized.append(email)
    if not normalized:
        return {"deleted": [], "skipped": []}
    from core.email.derivation import parent_has_allocations
    from core.storage.email.ownership import pool_protection
    from core.email.email_butler import service_facts

    deleted: list[str] = []
    skipped: list[dict] = []
    changed = False
    with record_store.transaction() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f'SELECT * FROM {postgres_store.qualified(spec.name)} '
                'WHERE lower(email) = ANY(%s) ORDER BY lower(email), id FOR UPDATE',
                ([item.lower() for item in normalized],),
            )
            rows = [record_store.merge_row(spec, row) for row in cur.fetchall()]
        by_email: dict[str, list[dict]] = {}
        for row in rows:
            by_email.setdefault(str(row.get("email") or "").lower(), []).append(row)
        for email in normalized:
            parents = by_email.get(email.lower(), [])
            if not parents:
                skipped.append({"email": email, "reason": "邮箱不存在", "reason_code": "email_not_found"})
                continue
            email_changed = False
            blocked_reason = ''
            for parent in parents:
                record_store.advisory_xact_lock(conn, 'registered-account:' + str(parent['email']).lower())
                if parent.get('status') == 'tombstone':
                    email_changed = True
                    continue
                protected, reason_code, _account = pool_protection(parent, conn=conn)
                if protected:
                    blocked_reason = reason_code
                    continue
                if parent_has_allocations(source, int(parent['id']), conn=conn):
                    policy = dict(parent.get('derivation_policy') or {})
                    policy['enabled'] = False
                    updated = record_store.patch_row(spec, int(parent['id']), {
                        'archived': True, 'status': 'disabled', 'derivation_policy': policy,
                        'pool_deleted_at': _now(),
                        'note': '母资源关联已有子地址，已停止新分配并保留历史恢复资料',
                    }, conn=conn)
                    email_changed = bool(updated) or email_changed
                else:
                    service_facts.enqueue_return(source, parent, conn=conn)
                    updated = record_store.patch_row(spec, int(parent['id']), {
                        'status': 'tombstone', 'deleted_at': _now(), 'pool_deleted_at': _now(),
                    }, conn=conn)
                    email_changed = bool(updated) or email_changed
            if email_changed:
                deleted.append(email)
                changed = True
            elif blocked_reason:
                skipped.append({
                    "email": email,
                    "reason": "邮箱仍关联本地账号，不能删除"
                    if blocked_reason == "email_account_linked"
                    else "邮箱已确认注册成功，不能删除",
                    "reason_code": blocked_reason,
                })
            else:
                skipped.append({"email": email, "reason": "邮箱不存在", "reason_code": "email_not_found"})
    kind = _POOL_EXPORT_KINDS.get(spec.name)
    if changed and kind:
        compat_export.schedule(kind)
    return {"deleted": deleted, "skipped": skipped}


def _delete_pool_email(spec, email: str) -> bool:
    source = next((name for name, candidate in _POOL_SOURCE_SPECS.items() if candidate.name == spec.name), None)
    from core.email.derivation import parent_has_allocations

    # 与派生领取争用同一母记录行锁；检查与删除不能跨事务，否则会删除刚被子地址引用的母资源。
    # 历史大小写重复行仍按完整邮箱一起处理，逐行保留被子地址引用的恢复资料。
    changed = False
    with record_store.transaction() as conn:
        with conn.cursor() as cur:
            cur.execute(f'SELECT * FROM {postgres_store.qualified(spec.name)} '
                        'WHERE lower(email) = lower(%s) ORDER BY id FOR UPDATE', (str(email or "").strip(),))
            parents = [record_store.merge_row(spec, row) for row in cur.fetchall()]
        for parent in parents:
            from core.storage.email.local_imports import pool_mutation_protected

            record_store.advisory_xact_lock(conn, 'registered-account:' + str(parent['email']).lower())
            if parent.get('status') == 'tombstone':
                changed = True
                continue
            if pool_mutation_protected(parent, conn=conn):
                continue
            if source and parent_has_allocations(source, int(parent["id"]), conn=conn):
                policy = dict(parent.get("derivation_policy") or {})
                policy["enabled"] = False
                updated = record_store.patch_row(spec, int(parent["id"]), {
                    "archived": True, "status": "disabled", "derivation_policy": policy,
                    "pool_deleted_at": _now(),
                    "note": "母资源关联已有子地址，已停止新分配并保留历史恢复资料",
                }, conn=conn)
                changed = bool(updated) or changed
            else:
                from core.email.email_butler import service_facts
                if source:
                    service_facts.enqueue_return(source, parent, conn=conn)
                updated = record_store.patch_row(spec, int(parent['id']),
                    {'status': 'tombstone', 'deleted_at': _now(), 'pool_deleted_at': _now()}, conn=conn)
                changed = bool(updated) or changed
    kind = _POOL_EXPORT_KINDS.get(spec.name)
    if changed and kind:
        compat_export.schedule(kind)
    return bool(changed)


def _pool_summary(spec, statuses: tuple[str, ...]) -> dict:
    result = {status: 0 for status in statuses}
    table = postgres_store.qualified(spec.name)
    from psycopg.rows import dict_row
    record_store.init()
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f"SELECT COALESCE(status, 'available') AS status, COUNT(*) AS count, "
                    "COUNT(*) FILTER (WHERE data->>'email_invalid' = 'true') AS invalid_count "
                    f"FROM {table} WHERE COALESCE(status,'')<>'tombstone' "
                    "AND COALESCE(data->>'pool_deleted_at','')='' GROUP BY 1")
        rows = cur.fetchall()
    for row in rows:
        result[str(row["status"])] = int(row["count"]) - (int(row["invalid_count"]) if row["status"] == "available" else 0)
    result["total"] = sum(int(row["count"]) for row in rows)
    result["email_invalid_count"] = sum(int(row["invalid_count"]) for row in rows)
    return result


def email_pool_secret(source: str, email: str, field: str) -> str:
    """按需读取一条邮箱素材的敏感字段；普通列表永不调用。"""
    spec = _POOL_SOURCE_SPECS.get(str(source or "").strip())
    if spec is None:
        raise ValueError("邮箱来源非法")
    row = _pool_row_by_email(spec, email)
    if row is None:
        raise LookupError("邮箱不存在")
    account = None
    if row.get("registered_account_id"):
        account = record_store.get_row(record_store.ACCOUNTS, int(row["registered_account_id"]))
    if account is None:
        account = record_store.get_row_by(record_store.ACCOUNTS, "email", row.get("email"), lower=True)
    key = str(field or "").strip()
    if key == "access_token":
        return str((account or {}).get("access_token") or row.get("access_token") or "")
    if key == "account_copy_line":
        return _account_line(account) if account else ""
    if key == "copy_line":
        if spec is record_store.OUTLOOK_POOL:
            return _outlook_line(row)
        if spec is record_store.GENERIC_API_POOL:
            line = _generic_api_email_line(row)
            return line + '----' + str(row['expires_at']) if row.get('expires_at') else line
        return str(row.get("email") or "")
    if key in {"password", "client_id", "refresh_token", "code_url"}:
        return str(row.get(key) or "")
    raise ValueError("不支持的敏感字段")

def import_outlook_accounts(records: list[dict]) -> tuple[int, int]:
    """
    批量导入 Outlook 账号。
    records 元素：{email, password, client_id, refresh_token}
    返回 (新增数, 跳过数)。
    """
    from core.storage.email.local_imports import import_resources

    return import_resources(records, source="outlook")


def import_registered_email_accounts(records: list[dict], source: str | None, *,
                                     _service_fact_confirmed=False, _conn=None) -> tuple[int, int]:
    """
    把邮箱素材直接导入为“已注册成功账号”，用于跳过注册、直接在账号页补跑 Codex 授权。

    source:
      - outlook: records 元素 {email,password,client_id,refresh_token[,access_token,totp_secret]}
      - generic_api: records 元素 {email,code_url[,access_token,totp_secret]}

    返回 (已接收数, 跳过数)。中央永久事实确认前保留 pending_sync；确认后才新增账号并标记 used。
    """
    source = (source or "").strip().lower()
    if source not in ("outlook", "generic_api"):
        raise ValueError("source 必须显式传入 outlook / generic_api")
    if not _service_fact_confirmed:
        from core.storage.email.local_imports import import_resources
        return import_resources(records, source=source, _as_registered=True)

    record_store.init()
    inserted = skipped = 0
    accounts_changed = outlook_changed = generic_changed = False
    import_note = "导入为已注册账号，用于 Codex 授权"
    with (nullcontext(_conn) if _conn is not None else record_store.transaction()) as conn:
        from core.storage.email.validity import facts_for_address, lock_email_validity

        lock_email_validity(conn, shared=True)
        for raw in records:
            email = (raw.get("email") or "").strip()
            if not email:
                skipped += 1
                continue

            # 账号唯一性与对应邮箱池的状态变更必须一起判定；事务级业务键锁住
            # 跨进程的“检查后插入”窗口，数据库 identity 负责生成新 ID。
            pool_spec = record_store.GENERIC_API_POOL if source == 'generic_api' else record_store.OUTLOOK_POOL
            pool_row = _locked_row_by_email(conn, pool_spec, email)
            record_store.advisory_xact_lock(conn, f"registered-account:{email.lower()}")
            from core.storage.email import address_allocations as email_address_allocations

            if email_address_allocations.find_allocation(address=email, conn=conn) is not None:
                skipped += 1
                continue
            if _locked_row_by_email(conn, record_store.ACCOUNTS, email) is not None:
                skipped += 1
                continue

            now = _now()
            original_line = email
            if source == "generic_api":
                code_url = (raw.get("code_url") or raw.get("url") or "").strip()
                if not code_url:
                    skipped += 1
                    continue
                pool_changes = {
                    "code_url": code_url,
                    "status": "used",
                    "used_at": (pool_row or {}).get("used_at") or now,
                    "completed_at": (pool_row or {}).get("completed_at") or now,
                    "note": (pool_row or {}).get("note") or import_note,
                }
                if pool_row is None:
                    pool_payload = {"email": email, **pool_changes, "imported_at": now}
                    pool_id = record_store.insert_row(pool_spec, pool_payload, conn=conn)
                    pool_row = {**pool_payload, "id": pool_id}
                else:
                    pool_row = {**pool_row, **pool_changes}
                original_line = _generic_api_email_line(pool_row)
            else:
                password = (raw.get("password") or "").strip()
                client_id = (raw.get("client_id") or raw.get("clientId") or "").strip()
                refresh_token = (raw.get("refresh_token") or raw.get("refreshToken") or "").strip()
                if not (password and client_id and refresh_token):
                    skipped += 1
                    continue
                pool_changes = {
                    "password": password,
                    "client_id": client_id,
                    "refresh_token": refresh_token,
                    "status": "used",
                    "used_at": (pool_row or {}).get("used_at") or now,
                    "completed_at": (pool_row or {}).get("completed_at") or now,
                    "note": (pool_row or {}).get("note") or import_note,
                }
                if pool_row is None:
                    pool_payload = {"email": email, **pool_changes, "imported_at": now}
                    pool_id = record_store.insert_row(pool_spec, pool_payload, conn=conn)
                    pool_row = {**pool_payload, "id": pool_id}
                else:
                    pool_row = {**pool_row, **pool_changes}
                original_line = _outlook_line(pool_row)

            access_token = (raw.get("access_token") or raw.get("token") or "").strip()
            totp_secret = (raw.get("totp_secret") or raw.get("totp") or "").strip() or None
            account = {
                "email": email,
                "created_at": now,
                "access_token": access_token,
                "totp_secret": totp_secret,
                "user_id": raw.get("user_id"),
                "user_name": raw.get("user_name") or "Imported Account",
                "plan_type": raw.get("plan_type"),
                "expires_at": raw.get("expires_at"),
                "device_id": raw.get("device_id"),
                "proxy_used": raw.get("proxy_used"),
                "email_source": source,
                "extra_json": json.dumps({"imported_registered": True}, ensure_ascii=False),
                "codex_status": raw.get("codex_status") or "",
                "codex_error": raw.get("codex_error"),
                "updated_at": now,
                "original_email_line": original_line,
            }
            if source == "outlook":
                account.update({
                    "password": pool_row.get("password"),
                    "client_id": pool_row.get("client_id"),
                    "refresh_token": pool_row.get("refresh_token"),
                })
            email_facts = facts_for_address(email, source=source, conn=conn)
            if email_facts["email_invalid"]:
                account.update(email_facts)
            account_id = record_store.insert_row(record_store.ACCOUNTS, account, conn=conn)

            pool_changes.update({
                "registered_account_id": account_id,
                "access_token": access_token,
            })
            if totp_secret:
                pool_changes["totp_secret"] = totp_secret
            record_store.patch_row(pool_spec, int(pool_row["id"]), pool_changes, conn=conn)
            inserted += 1
            accounts_changed = True
            if source == "outlook":
                outlook_changed = True
            else:
                generic_changed = True

    if generic_changed:
        compat_export.schedule("generic_api_emails")
    return inserted, skipped


def claim_next_outlook() -> dict | None:
    """原子领取一个可用 Outlook 账号并标记为 used。"""
    row = record_store.claim_next_row(
        record_store.OUTLOOK_POOL,
        changes={"status": "used", "used_at": _now(), "note": None},
        where="status = %s AND COALESCE(data->>'email_invalid', 'false') <> 'true'",
        params=("available",),
    )
    return _decorate_outlook(row) if row else None


def release_outlook(email: str, status: str = "available", note: str | None = None) -> bool:
    """把账号状态改回 available，或标记为 used/failed/disabled。"""
    return _release_pool_email(record_store.OUTLOOK_POOL, email, status=status, note=note)


def release_unconsumed_outlook(email: str, note: str | None = None) -> bool:
    """原子回收未生成本地账号且仍为 used 的 Outlook 邮箱。"""
    address = str(email or "").strip()
    changes: dict[str, Any] = {"status": "available", "used_at": None}
    if note is not None:
        changes["note"] = note
    account_table = postgres_store.qualified(record_store.ACCOUNTS.name)
    with record_store.transaction() as conn:
        record_store.advisory_xact_lock(conn, f"registered-account:{address.lower()}")
        rows = record_store.patch_rows_where_returning(
            record_store.OUTLOOK_POOL,
            changes=changes,
            where=(
                'lower("email") = lower(%s) AND "status" = %s '
                f"AND NOT EXISTS (SELECT 1 FROM {account_table} a "
                'WHERE lower(a."email") = lower(%s))'
            ),
            params=(address, "used", address),
            conn=conn,
        )
    return bool(rows)


def delete_outlook(email: str) -> bool:
    """从邮箱池彻底删除一个邮箱（按 email 匹配）。返回是否删到。"""
    return _delete_pool_email(record_store.OUTLOOK_POOL, email)


def list_outlook_pool(status: str | None = None, limit: int = 500) -> list[dict]:
    with _LOCK:
        account_by_email = {
            (a.get("email") or "").lower(): a
            for a in _load_accounts()
        }
        rows = _load_outlook()
        if status:
            rows = [r for r in rows if r.get("status") == status]
        rows = sorted(rows, key=lambda x: int(x.get("id") or 0), reverse=True)
        return [_decorate_outlook(r, account_by_email) for r in rows[:limit]]


def outlook_pool_summary() -> dict:
    return _pool_summary(record_store.OUTLOOK_POOL, ("available", "used", "failed"))


def get_outlook_by_email(email: str) -> dict | None:
    row = _pool_row_by_email(record_store.OUTLOOK_POOL, email)
    return _decorate_outlook(row) if row else None


# ============================================================
# generic_api email pool
# ============================================================

def import_generic_api_emails(records: list[dict]) -> tuple[int, int]:
    """
    批量导入通用 API 取码邮箱。
    records 元素：{email, code_url}
    返回 (新增数, 跳过数)。
    """
    from core.storage.email.local_imports import import_resources

    inserted, skipped = import_resources(records, source="generic_api")
    if inserted:
        compat_export.schedule("generic_api_emails")
    return inserted, skipped


def claim_next_generic_api_email() -> dict | None:
    """原子领取一个可用通用 API 邮箱并标记为 used。"""
    row = record_store.claim_next_row(
        record_store.GENERIC_API_POOL,
        changes={"status": "used", "used_at": _now(), "note": None},
        where="status = %s AND COALESCE(data->>'email_invalid', 'false') <> 'true'",
        params=("available",),
    )
    if row:
        compat_export.schedule("generic_api_emails")
    return _decorate_generic_api_email(row) if row else None


def release_generic_api_email(email: str, status: str = "available", note: str | None = None) -> bool:
    """把通用 API 邮箱状态改回 available，或标记为 failed/used。"""
    return _release_pool_email(record_store.GENERIC_API_POOL, email, status=status, note=note)


def release_unconsumed_generic_api_email(email: str, note: str | None = None) -> bool:
    """原子回收未生成本地账号且仍为 used 的通用 API 邮箱。"""
    address = str(email or "").strip()
    changes: dict[str, Any] = {"status": "available", "used_at": None}
    if note is not None:
        changes["note"] = note
    account_table = postgres_store.qualified(record_store.ACCOUNTS.name)
    with record_store.transaction() as conn:
        record_store.advisory_xact_lock(conn, f"registered-account:{address.lower()}")
        rows = record_store.patch_rows_where_returning(
            record_store.GENERIC_API_POOL,
            changes=changes,
            where=(
                'lower("email") = lower(%s) AND "status" = %s '
                f"AND NOT EXISTS (SELECT 1 FROM {account_table} a "
                'WHERE lower(a."email") = lower(%s))'
            ),
            params=(address, "used", address),
            conn=conn,
        )
    if rows:
        compat_export.schedule("generic_api_emails")
    return bool(rows)


def delete_generic_api_email(email: str) -> bool:
    """从通用 API 邮箱池彻底删除一个邮箱。"""
    return _delete_pool_email(record_store.GENERIC_API_POOL, email)


def list_generic_api_email_pool(status: str | None = None, limit: int = 500) -> list[dict]:
    with _LOCK:
        account_by_email = {
            (a.get("email") or "").lower(): a
            for a in _load_accounts()
        }
        rows = _load_generic_api_emails()
        if status:
            rows = [r for r in rows if r.get("status") == status]
        rows = sorted(rows, key=lambda x: int(x.get("id") or 0), reverse=True)
        return [_decorate_generic_api_email(r, account_by_email) for r in rows[:limit]]


def generic_api_email_pool_summary() -> dict:
    return _pool_summary(record_store.GENERIC_API_POOL, ("available", "used", "failed"))


def get_generic_api_email_by_email(email: str) -> dict | None:
    row = _pool_row_by_email(record_store.GENERIC_API_POOL, email)
    return _decorate_generic_api_email(row) if row else None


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


def migrate_legacy_files() -> dict:
    """
    把历史 accounts/*.json、outlook_accounts.txt、outlook_accounts_used.json
    迁移到当前 PostgreSQL 主存储及兼容导出文件。多次调用是幂等的。
    """
    summary = {
        "accounts_imported": 0,
        "outlook_imported": 0,
        "outlook_skipped": 0,
    }
    accounts_dir = _PROJECT_ROOT / "accounts"
    if accounts_dir.exists():
        for jf in accounts_dir.glob("*.json"):
            try:
                data = json.loads(jf.read_text(encoding="utf-8"))
                if not data.get("email") or not data.get("access_token"):
                    continue
                extra = data.get("extra") or {}
                user = extra.get("user") or {}
                account = extra.get("account") or {}
                insert_account(
                    email=data["email"],
                    access_token=data["access_token"],
                    totp_secret=data.get("totp_secret"),
                    user_id=user.get("id"),
                    user_name=user.get("name"),
                    plan_type=account.get("planType"),
                    expires_at=extra.get("expires"),
                    device_id=extra.get("device_id"),
                    extra=extra,
                )
                summary["accounts_imported"] += 1
            except Exception:
                continue

    for txt in (_PROJECT_ROOT / "outlook_accounts.txt",):
        if txt.exists():
            records = []
            for line in txt.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split("----")
                # 支持 4 段或 6 段格式
                if len(parts) == 4:
                    email, password, client_id, refresh_token = (p.strip() for p in parts)
                elif len(parts) == 6:
                    email, password, client_id, refresh_token, _, _ = (p.strip() for p in parts)
                else:
                    continue
                records.append({
                    "email": email,
                    "password": password,
                    "client_id": client_id,
                    "refresh_token": refresh_token,
                })
            ins, skip = import_outlook_accounts(records)
            summary["outlook_imported"] += ins
            summary["outlook_skipped"] += skip

    used = _PROJECT_ROOT / "outlook_accounts_used.json"
    if used.exists():
        try:
            emails = json.loads(used.read_text(encoding="utf-8"))
            for email in emails:
                release_outlook(email, status="used")
        except Exception:
            pass

    return summary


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


def _find_domain_email(rows: list[dict], email: str) -> dict | None:
    target = (email or "").lower()
    return next((r for r in rows if (r.get("email") or "").lower() == target), None)


def claim_next_domain_email(email: str) -> dict:
    """记录一个新生成的域名邮箱地址，并立即标记为当前任务已领取。"""
    target = str(email or "").strip()
    with record_store.transaction() as conn:
        from core.storage.email.validity import lock_email_validity

        lock_email_validity(conn, shared=True)
        existing = _locked_row_by_email(conn, record_store.DOMAIN_POOL, target)
        if existing:
            if existing.get("email_invalid") is True:
                raise ValueError("邮箱已标记失效，不能作为新任务的领取地址")
            return existing
        row_id = record_store.upsert_row_by(record_store.DOMAIN_POOL, "email", {
            "email": target,
            "status": "used",
            "used_at": _now(),
            "note": None,
            "created_at": _now(),
        }, conn=conn)
        row = record_store.get_row(record_store.DOMAIN_POOL, row_id, conn=conn) or {}
    compat_export.schedule("domain_emails")
    return row


def release_domain_email(email: str, status: str = "available", note: str | None = None) -> bool:
    """更新域名邮箱状态。"""
    return _release_pool_email(record_store.DOMAIN_POOL, email, status=status, note=note)


def release_unconsumed_domain_email(email: str, note: str | None = None) -> bool:
    """原子回收未生成本地账号且仍为 used 的域名邮箱。"""
    address = str(email or "").strip()
    changes: dict[str, Any] = {"status": "available", "used_at": None}
    if note is not None:
        changes["note"] = note
    account_table = postgres_store.qualified(record_store.ACCOUNTS.name)
    with record_store.transaction() as conn:
        record_store.advisory_xact_lock(conn, f"registered-account:{address.lower()}")
        rows = record_store.patch_rows_where_returning(
            record_store.DOMAIN_POOL,
            changes=changes,
            where=(
                'lower("email") = lower(%s) AND "status" = %s '
                f"AND NOT EXISTS (SELECT 1 FROM {account_table} a "
                'WHERE lower(a."email") = lower(%s))'
            ),
            params=(address, "used", address),
            conn=conn,
        )
    if rows:
        compat_export.schedule("domain_emails")
    return bool(rows)


def get_domain_email_by_email(email: str) -> dict | None:
    return _pool_row_by_email(record_store.DOMAIN_POOL, email)


def list_domain_email_pool(status: str | None = None, limit: int = 500) -> list[dict]:
    with _LOCK:
        rows = sorted(_load_domain_pool(), key=lambda x: int(x.get("id") or 0), reverse=True)
        if status:
            rows = [r for r in rows if r.get("status") == status]
        return [dict(r) for r in rows[:limit]]


def domain_email_pool_summary() -> dict:
    return _pool_summary(record_store.DOMAIN_POOL, ("available", "used", "failed"))


def delete_domain_email(email: str) -> bool:
    """从域名邮箱池删除一个邮箱。"""
    return _delete_pool_email(record_store.DOMAIN_POOL, email)


# ============================================================
# iCloud Hide My Email pool（本地状态镜像）
# ============================================================

def _load_icloud_hide_pool() -> list[dict]:
    return _load_table(record_store.ICLOUD_HIDE_POOL)


def _save_icloud_hide_pool(rows: list[dict]) -> None:
    _sync_table(record_store.ICLOUD_HIDE_POOL, rows)


def _find_icloud_hide_email(rows: list[dict], email: str) -> dict | None:
    target = (email or "").strip().lower()
    return next((r for r in rows if (r.get("email") or "").strip().lower() == target), None)


def sync_icloud_hide_aliases(aliases: list[dict], account_id: str, *, full_snapshot: bool = True) -> dict:
    """把 sidecar 返回的 HME 别名同步到本地池，保留本地领取/失败状态。"""
    record_store.init()
    account_key = str(account_id or "").strip()
    now = _now()
    inserted = updated = disabled = 0
    remote_emails: set[str] = set()
    with record_store.transaction() as conn:
        from core.storage.email.validity import lock_email_validity

        lock_email_validity(conn, shared=True)
        group_scope_key = f"icloud_account:{account_key}"
        with conn.cursor() as cur:
            cur.execute(
                f"SELECT data->'email_invalid_scopes'->%s AS scope "
                f"FROM {postgres_store.qualified(record_store.ICLOUD_HIDE_POOL.name)} "
                "WHERE account_id=%s AND data->>'email_invalid'='true' "
                "AND data->'email_invalid_scopes' ? %s ORDER BY updated_at DESC, id DESC LIMIT 1",
                (group_scope_key, account_key, group_scope_key),
            )
            group_row = cur.fetchone()
        group_scope = (group_row or {}).get("scope")
        for raw in aliases or []:
            email = str(raw.get("email") or "").strip()
            if not email or "@" not in email:
                continue
            normalized_email = email.lower()
            remote_emails.add(normalized_email)
            active = bool(raw.get("active", True))

            # 与 insert_account 使用同一个业务键，避免同步恰好跨过账号创建提交
            # 时把已注册别名误判成 available。
            record_store.advisory_xact_lock(conn, f"registered-account:{normalized_email}")
            registered = record_store.get_row_by(
                record_store.ACCOUNTS, "email", email, lower=True, conn=conn,
            ) is not None
            row = _locked_row_by_email(conn, record_store.ICLOUD_HIDE_POOL, email)
            if row is None:
                status = "used" if registered else ("available" if active else "disabled")
                payload = {
                    "email": email,
                    "status": status,
                    "used_at": now if status == "used" else None,
                    "note": None,
                    "account_id": account_key,
                    "anonymous_id": str(raw.get("anonymousId") or raw.get("anonymous_id") or "").strip(),
                    "label": str(raw.get("label") or "").strip(),
                    "forward_to_email": str(raw.get("forwardToEmail") or raw.get("forward_to_email") or "").strip(),
                    "remote_created_at": str(raw.get("createdAt") or raw.get("created_at") or "").strip(),
                    "remote_active": active,
                    "synced_at": now,
                }
                # 只继承副号整体失效依据，单账号标记不向同副号新别名扩散。
                if isinstance(group_scope, dict):
                    payload.update({
                        "email_invalid": True,
                        "email_invalid_reason": group_scope.get("reason") or "",
                        "email_invalid_source": group_scope.get("source") or "manual",
                        "email_invalid_at": group_scope.get("at") or now,
                        "email_invalid_email": email,
                        "email_invalid_scopes": {group_scope_key: dict(group_scope)},
                    })
                row_id = record_store.insert_row(
                    record_store.ICLOUD_HIDE_POOL, payload, conn=conn,
                )
                row = {**payload, "id": row_id}
                from core.email.email_butler import service_facts
                service_facts.enqueue_import('icloud_hide', row, conn=conn, final_status=status)
                row['status'] = 'pending_sync'
                inserted += 1
            else:
                updated += 1

            changes: dict[str, Any] = {
                "account_id": account_key,
                "anonymous_id": str(raw.get("anonymousId") or raw.get("anonymous_id") or "").strip(),
                "label": str(raw.get("label") or "").strip(),
                "forward_to_email": str(raw.get("forwardToEmail") or raw.get("forward_to_email") or "").strip(),
                "remote_created_at": str(raw.get("createdAt") or raw.get("created_at") or "").strip(),
                "remote_active": active,
                "synced_at": now,
            }
            remove_data_keys: tuple[str, ...] = ()
            if registered and row.get('status') != 'pending_sync':
                changes.update({
                    "status": "used",
                    "used_at": row.get("used_at") or now,
                })
                remove_data_keys = ("disabled_reason",)
            elif not active and row.get("status") == "available":
                changes.update({
                    "status": "disabled",
                    "disabled_reason": "remote_inactive",
                })
                disabled += 1
            elif (
                active
                and row.get("status") == "disabled"
                and (
                    row.get("disabled_reason") in {"remote_inactive", "remote_missing"}
                    # Older forward-target compatibility checks disabled the
                    # row without recording a reason. Once the remote alias
                    # is active again, treat that legacy route-only state as
                    # recoverable; explicit/manual disables remain disabled.
                    or (not row.get("disabled_reason") and not row.get("note"))
                )
            ):
                changes.update({
                    "status": "available",
                    "used_at": None,
                })
                remove_data_keys = ("disabled_reason",)
            record_store.patch_row(
                record_store.ICLOUD_HIDE_POOL,
                int(row["id"]),
                changes,
                conn=conn,
                remove_data_keys=remove_data_keys,
            )

        if full_snapshot:
            existing_rows = record_store.list_rows(
                record_store.ICLOUD_HIDE_POOL,
                where='"account_id" = %s',
                params=(account_key,),
                order_by="id",
                conn=conn,
            )
            for row in existing_rows:
                if str(row.get("email") or "").strip().lower() in remote_emails:
                    continue
                if row.get("status") == "available":
                    record_store.patch_row(
                        record_store.ICLOUD_HIDE_POOL,
                        int(row["id"]),
                        {
                            "status": "disabled",
                            "disabled_reason": "remote_missing",
                            "remote_active": False,
                            "synced_at": now,
                        },
                        conn=conn,
                    )
                    disabled += 1

    return {
        "inserted": inserted,
        "updated": updated,
        "disabled": disabled,
        "total": record_store.count_rows(record_store.ICLOUD_HIDE_POOL),
    }


def claim_next_icloud_hide_email(
    account_id: str | None = None,
    *,
    account_ids: list[str] | None = None,
    batch_id: str | None = None,
    job_id: int | None = None,
    email_source: str | None = None,
) -> dict | None:
    """原子领取 HME 邮箱，并在同一事务写入可选的批次去重记录。"""
    if account_ids is not None:
        normalized_ids = [str(value or "").strip() for value in account_ids if str(value or "").strip()]
        if not normalized_ids:
            return None
    else:
        normalized_ids = None
    where = ["status = %s", "COALESCE(data->>'remote_active', 'true') <> 'false'",
             "COALESCE(data->>'email_invalid', 'false') <> 'true'"]
    params: list[Any] = ["available"]
    if account_id:
        where.append("account_id = %s")
        params.append(str(account_id))
    if normalized_ids is not None:
        where.append("account_id = ANY(%s)")
        params.append(normalized_ids)
    normalized_batch = str(batch_id or "").strip()
    if normalized_batch:
        claims_table = postgres_store.qualified(
            record_store.REGISTRATION_BATCH_EMAIL_CLAIMS.name
        )
        jobs_table = postgres_store.qualified(record_store.JOBS.name)
        pool_name = postgres_store.quote_identifier(record_store.ICLOUD_HIDE_POOL.name)
        where.append(
            "NOT EXISTS ("
            f"SELECT 1 FROM {claims_table} AS claimed "
            "WHERE claimed.batch_id = %s "
            f"AND lower(claimed.email) = lower({pool_name}.email)"
            ")"
        )
        params.append(normalized_batch)
        # 兼容 registration_batch_email_claims 上线前已写入的批次任务。
        # 原子领取必须在选中池记录之前排除它们，不能依赖服务层二次登记。
        where.append(
            "NOT EXISTS ("
            f"SELECT 1 FROM {jobs_table} AS historical "
            "WHERE historical.batch_id = %s "
            f"AND lower(historical.email) = lower({pool_name}.email)"
            ")"
        )
        params.append(normalized_batch)
    changes = {"status": "used", "used_at": _now(), "note": None}
    if not normalized_batch:
        return record_store.claim_next_row(
            record_store.ICLOUD_HIDE_POOL,
            changes=changes,
            where=" AND ".join(where),
            params=params,
        )

    class _BatchClaimConflict(RuntimeError):
        pass

    # NOT EXISTS 与池行锁覆盖常规并发；极窄窗口内若另一事务的 claim 尚未
    # 可见，唯一键冲突会触发整笔回滚，再从下一个候选重新领取。
    from psycopg.errors import DeadlockDetected

    for _attempt in range(8):
        try:
            with record_store.transaction() as conn:
                row = record_store.claim_next_row(
                    record_store.ICLOUD_HIDE_POOL,
                    changes=changes,
                    where=" AND ".join(where),
                    params=params,
                    conn=conn,
                )
                if row is None:
                    return None
                address = str(row.get("email") or "").strip().lower()
                claimed_at = _now()
                claim_key = f"{normalized_batch}\x1f{address}"
                inserted = record_store.insert_row_if_absent(
                    record_store.REGISTRATION_BATCH_EMAIL_CLAIMS,
                    "claim_key",
                    {
                        "claim_key": claim_key,
                        "batch_id": normalized_batch,
                        "email": address,
                        "job_id": int(job_id) if job_id is not None else None,
                        "email_source": str(email_source or "icloud_hide").strip()
                        or "icloud_hide",
                        "claimed_at": claimed_at,
                    },
                    conn=conn,
                )
                if inserted is None:
                    raise _BatchClaimConflict(claim_key)
                return row
        except _BatchClaimConflict:
            continue
        except DeadlockDetected:
            # This transaction only claims an available mailbox and writes its
            # idempotent batch claim. Retrying a PostgreSQL deadlock is safe;
            # never apply this policy to password/OTP or remote registration
            # requests whose result may already be irreversible.
            if _attempt >= 2:
                raise
            delay = 0.05 * (_attempt + 1)
            logger.warning(
                "iCloud HME 批次邮箱领取遇到 deadlock，准备重试 (%s/2)",
                _attempt + 1,
            )
            time.sleep(delay)
    raise RuntimeError("iCloud HME 批次邮箱并发领取冲突次数过多，请稍后重试")


def release_icloud_hide_email(email: str, status: str = "available", note: str | None = None) -> bool:
    """更新 HME 别名的本地池状态；不会停用或删除 Apple 侧地址。"""
    extra = {"disabled_reason": "manual" if status == "disabled" else None}
    return _release_pool_email(record_store.ICLOUD_HIDE_POOL, email, status=status, note=note, extra=extra)


def release_unconsumed_icloud_hide_email(email: str, note: str | None = None) -> bool:
    """原子回收未生成本地账号且仍为 used 的 HME 别名。"""
    address = str(email or "").strip()
    changes: dict[str, Any] = {"status": "available", "used_at": None}
    if note is not None:
        changes["note"] = note
    account_table = postgres_store.qualified(record_store.ACCOUNTS.name)
    with record_store.transaction() as conn:
        record_store.advisory_xact_lock(conn, f"registered-account:{address.lower()}")
        rows = record_store.patch_rows_where_returning(
            record_store.ICLOUD_HIDE_POOL,
            changes=changes,
            where=(
                'lower("email") = lower(%s) AND "status" = %s '
                "AND COALESCE(data->>'remote_active', 'true') <> 'false' "
                f"AND NOT EXISTS (SELECT 1 FROM {account_table} a "
                'WHERE lower(a."email") = lower(%s))'
            ),
            params=(address, "used", address),
            conn=conn,
        )
    return bool(rows)


def get_icloud_hide_email_by_email(email: str) -> dict | None:
    return _pool_row_by_email(record_store.ICLOUD_HIDE_POOL, email)


def list_icloud_hide_email_pool(status: str | None = None, limit: int = 500) -> list[dict]:
    with _LOCK:
        rows = sorted(_load_icloud_hide_pool(), key=lambda x: int(x.get("id") or 0), reverse=True)
        if status:
            rows = [row for row in rows if row.get("status") == status]
        return [dict(row) for row in rows[:limit]]


def icloud_hide_email_pool_summary() -> dict:
    return _pool_summary(record_store.ICLOUD_HIDE_POOL, ("available", "used", "failed", "disabled"))


def icloud_hide_email_pool_summary_by_account(account_ids: list[str] | None = None) -> list[dict]:
    """按 sidecar 账号汇总本地 HME 别名池状态。"""
    normalized_ids = None
    if account_ids is not None:
        normalized_ids = [str(value or "").strip() for value in account_ids if str(value or "").strip()]
        if not normalized_ids:
            return []

    table = postgres_store.qualified(record_store.ICLOUD_HIDE_POOL.name)
    from psycopg.rows import dict_row

    where = ""
    params: tuple[Any, ...] = ()
    if normalized_ids is not None:
        where = ' WHERE "account_id" = ANY(%s)'
        params = (normalized_ids,)
    record_store.init()
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            f'''SELECT COALESCE("account_id", '') AS account_id,
                       COALESCE(status, 'available') AS status,
                       COUNT(*) AS count,
                       COUNT(*) FILTER (WHERE data->>'email_invalid' = 'true') AS invalid_count
                  FROM {table}{where}
                 GROUP BY 1, 2
                 ORDER BY 1, 2''',
            params,
        )
        rows = cur.fetchall()

    statuses = ("available", "used", "failed", "disabled")
    grouped: dict[str, dict[str, Any]] = {}
    for row in rows:
        account_key = str(row["account_id"] or "")
        item = grouped.setdefault(
            account_key,
            {"account_id": account_key, **{status: 0 for status in statuses}, "total": 0, "email_invalid_count": 0},
        )
        status = str(row["status"] or "available")
        count = int(row["count"] or 0)
        if status not in item:
            item[status] = 0
        invalid_count = int(row["invalid_count"] or 0)
        item[status] += count - (invalid_count if status == "available" else 0)
        item["total"] += count
        item["email_invalid_count"] += invalid_count
    return [grouped[key] for key in sorted(grouped)]


def delete_icloud_hide_email(email: str) -> bool:
    """只删除 turb 的本地镜像；Apple 侧别名不受影响，下次同步可能重新出现。"""
    return _delete_pool_email(record_store.ICLOUD_HIDE_POOL, email)


compat_export.register("domain_emails", _export_domain_pool)
