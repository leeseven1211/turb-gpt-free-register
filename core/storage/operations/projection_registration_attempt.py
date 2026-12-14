"""注册 Attempt 及历史注册来源的状态和诊断材料。"""
from __future__ import annotations

from typing import Any

from core.operations.errors import REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES
from core.storage.operations import common as _common
from core.storage.operations import projection_orm as orm
from core.storage.orm.operation_entities import OperationTask as Task
from core.storage.orm.registration_entities import RegistrationRun as Run


def _upsert_attempt(cur, *, root_job_id: int, job: dict, account: dict | None) -> int:
    state = _common._account_state(account)
    extra = _common._account_extra(account)
    raw_checkpoint = str(extra.get("registration_checkpoint") or "").strip().lower()
    attempt_data = {"legacy_root_job_id": root_job_id}
    if raw_checkpoint in _common._LEGACY_REGISTRATION_CHECKPOINT_MAP:
        attempt_data.update({
            "legacy_registration_checkpoint": raw_checkpoint,
            "legacy_checkpoint": raw_checkpoint,
            "checkpoint_migration": {
                "from": raw_checkpoint,
                "to": _common._LEGACY_REGISTRATION_CHECKPOINT_MAP[raw_checkpoint],
                "source": "operation_projection",
            },
        })
    cur.execute(
        f"""
        INSERT INTO {_common._table('registration_attempts')} (
            attempt_uuid, source_root_job_id, email_snapshot, account_id, checkpoint,
            remote_identity_state, remote_account_state, local_account_state, target_status,
            created_at, updated_at, completed_at, data
        ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb)
        ON CONFLICT (source_root_job_id) DO UPDATE SET
            email_snapshot=CASE WHEN EXCLUDED.email_snapshot <> '' THEN EXCLUDED.email_snapshot
                ELSE {_common._table('registration_attempts')}.email_snapshot END,
            account_id=COALESCE(EXCLUDED.account_id, {_common._table('registration_attempts')}.account_id),
            checkpoint=CASE WHEN COALESCE(array_position(ARRAY['created','email_claimed','auth_started','password_request_started','password_confirmed','otp_started','otp_confirmed','account_request_started','account_confirmed','token_obtained','core_persisted','postprocessing','completed','manual_reconcile','failed']::text[], {_common._table('registration_attempts')}.checkpoint), 0) >= COALESCE(array_position(ARRAY['created','email_claimed','auth_started','password_request_started','password_confirmed','otp_started','otp_confirmed','account_request_started','account_confirmed','token_obtained','core_persisted','postprocessing','completed','manual_reconcile','failed']::text[], EXCLUDED.checkpoint), 0) THEN {_common._table('registration_attempts')}.checkpoint ELSE EXCLUDED.checkpoint END,
            remote_identity_state=CASE WHEN
                {_common._table('registration_attempts')}.remote_identity_state='confirmed'
                AND EXCLUDED.remote_identity_state<>'confirmed'
                THEN {_common._table('registration_attempts')}.remote_identity_state
                WHEN {_common._table('registration_attempts')}.remote_identity_state='request_unknown'
                AND EXCLUDED.remote_identity_state IN ('unknown','','not_started')
                THEN {_common._table('registration_attempts')}.remote_identity_state
                WHEN EXCLUDED.remote_identity_state IN ('unknown','')
                THEN {_common._table('registration_attempts')}.remote_identity_state
                ELSE EXCLUDED.remote_identity_state END,
            remote_account_state=CASE WHEN
                {_common._table('registration_attempts')}.remote_account_state='confirmed'
                AND EXCLUDED.remote_account_state<>'confirmed'
                THEN {_common._table('registration_attempts')}.remote_account_state
                WHEN {_common._table('registration_attempts')}.remote_account_state='request_unknown'
                AND EXCLUDED.remote_account_state IN ('unknown','','not_started')
                THEN {_common._table('registration_attempts')}.remote_account_state
                WHEN EXCLUDED.remote_account_state IN ('unknown','')
                THEN {_common._table('registration_attempts')}.remote_account_state
                ELSE EXCLUDED.remote_account_state END,
            local_account_state=CASE WHEN {_common._table('registration_attempts')}.local_account_state IN ('persisted','saved') AND EXCLUDED.local_account_state IN ('missing','checkpoint_saved') THEN {_common._table('registration_attempts')}.local_account_state ELSE EXCLUDED.local_account_state END,
            -- 永久失效是不可逆事实。兼容任务同步时没有 account 行，不能把
            -- 已停用 Attempt 回写成 not_created 并重新开放注册重试。
            target_status=CASE
                WHEN {_common._table('registration_attempts')}.target_status='deactivated'
                THEN {_common._table('registration_attempts')}.target_status
                WHEN {_common._table('registration_attempts')}.target_status='request_unknown'
                    AND (
                        %s NOT IN ('success','partial_success')
                        OR EXCLUDED.target_status IN ('not_created','attention_required','request_unknown')
                    )
                THEN {_common._table('registration_attempts')}.target_status
                ELSE EXCLUDED.target_status END,
            updated_at=EXCLUDED.updated_at,
            completed_at=COALESCE(EXCLUDED.completed_at, {_common._table('registration_attempts')}.completed_at),
            data={_common._table('registration_attempts')}.data || EXCLUDED.data
        RETURNING id
        """,
        (
            _common._uuid("attempt", root_job_id), root_job_id,
            str((account or {}).get("email") or job.get("email") or "")[:320],
            int(account["id"]) if account and account.get("id") is not None else None,
            state["checkpoint"], state["remote_identity_state"], state["remote_account_state"],
            state["local_account_state"], state["target_status"],
            _common._legacy_registration_timestamp(job.get("created_at")) or _common._now(),
            _common._legacy_registration_timestamp(job.get("updated_at"))
            or _common._legacy_registration_timestamp(job.get("completed_at")) or _common._now(),
            _common._legacy_registration_timestamp(job.get("completed_at"))
            if state["target_status"] == "account_available" else None,
            _common._json(attempt_data), _common._status(job.get("status")),
        ),
    )
    return int(cur.fetchone()["id"])


def _registration_task_type(job: dict) -> str:
    value = str(job.get("job_type") or "registration").strip().lower()
    return value if value in {"registration", "registration_resume", "codex_retry", "twofa_retry"} else "registration"


def _next_registration_actions(
    job: dict,
    account: dict | None,
    target_status: str,
    *,
    remote_identity_state: str = "not_started",
    remote_account_state: str = "not_started",
) -> list[dict[str, Any]]:
    if str(target_status or "").strip().lower() in {
        "request_unknown", "attention_required", "manual_reconcile",
    }:
        return []
    if _common._status(job.get("status")) not in _common._TERMINAL_STATUSES:
        return []
    if str(target_status or "").strip().lower() == "deactivated" or _common._account_is_deactivated(account):
        return []
    source_job_id = int(job.get("id") or 0)
    if target_status == "email_verification_pending":
        return [{"action": "registration_resume", "label": "继续邮箱验证", "source_job_id": source_job_id}]
    if not account:
        if remote_identity_state in {"confirmed", "request_unknown"} or remote_account_state in {
            "confirmed", "request_unknown",
        }:
            return []
        return [{"action": "registration_retry", "label": "重新执行注册", "source_job_id": source_job_id}]
    snapshot = job.get("config_snapshot")
    if not isinstance(snapshot, dict):
        raw_data = job.get("data")
        snapshot = raw_data.get("config_snapshot") if isinstance(raw_data, dict) else None
    has_snapshot = isinstance(snapshot, dict)
    codex_enabled = bool(snapshot.get("codex_enabled", True)) if has_snapshot else True
    if codex_enabled and str(account.get("codex_status") or "") != "success":
        return [{"action": "codex_retry", "label": "补跑 Codex", "source_job_id": source_job_id}]
    extra = _common._account_extra(account)
    missing_setup = False
    from core.accounts.password_evidence import password_is_confirmed

    if (not has_snapshot or bool(snapshot.get("password_enabled", True))) and not password_is_confirmed(account):
        missing_setup = True
    if (not has_snapshot or bool(snapshot.get("twofa_enabled", True))) and (
        not str(account.get("totp_secret") or "").strip() or bool(extra.get("totp_setup_pending"))
    ):
        missing_setup = True
    if (not has_snapshot or bool(snapshot.get("plan_check_enabled", True))) and str(
        account.get("plan_check_status") or ""
    ).lower() != "success":
        missing_setup = True
    if missing_setup:
        return [{"action": "twofa_retry", "label": "补齐账号配置", "source_job_id": source_job_id}]
    return []


def _lookup_task(cur, source_system: str, source_id: str) -> int | None:
    row = orm.first(cur, Task, Task.source_system == source_system, Task.source_id == source_id, fields=[Task.id])
    return int(row['id']) if row else None


def _registration_run_cause_summary(cur, job_id: int, *, job_status: str) -> dict[str, Any]:
    """只投影 RegistrationRun 中已持久化的固定原因事实。"""
    if job_status not in {"request_unknown", "failed"}:
        return {}
    # 旧任务可早于 RegistrationRun 表，缺少原因事实时保持原失败投影。
    cur.execute("SELECT to_regclass(%s) AS name", (f"{_common._schema_name()}.registration_runs",))
    if not cur.fetchone()["name"]:
        return {}
    row = orm.first(cur, Run, Run.job_id == int(job_id), fields=[Run.status, Run.result_summary])
    if not row or str(row.get("status") or "") not in {"request_unknown", "failed"}:
        return {}
    source = _common._decode(row.get("result_summary"))
    source = source if isinstance(source, dict) else {}
    if str(row.get("status") or "") == "failed" and source.get("outcome") != "request_unknown":
        return {}
    safe: dict[str, Any] = {"outcome": "request_unknown"}
    cause_code = source.get("cause_code")
    if isinstance(cause_code, str) and cause_code in REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES:
        safe["cause_code"] = cause_code
    if type(source.get("register_response_confirmed")) is bool:
        safe["register_response_confirmed"] = source["register_response_confirmed"]
    return safe
