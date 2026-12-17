"""注册 Attempt 及历史注册来源的状态和诊断材料。"""
from __future__ import annotations

from typing import Any

from sqlalchemy.dialects.postgresql import insert

from core.operations.errors import REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES
from core.storage.operations import common as _common
from core.storage.operations import projection_orm as orm
from core.storage.orm.operation_commands import columns
from core.storage.orm.operation_entities import OperationTask as Task, RegistrationAttempt as Attempt
from core.storage.orm.registration_entities import RegistrationRun as Run


def _upsert_attempt(cur, *, root_job_id: int, job: dict, account: dict | None) -> int:
    return int(_upsert_attempt_state(cur, root_job_id=root_job_id, job=job, account=account)["id"])


def _incoming_attempt(root_job_id, job, account):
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
    completed_at = _common._legacy_registration_timestamp(job.get("completed_at"))
    return {
        **state,
        "email_snapshot": str((account or {}).get("email") or job.get("email") or "")[:320],
        "account_id": int(account["id"]) if account and account.get("id") is not None else None,
        "updated_at": _common._legacy_registration_timestamp(job.get("updated_at")) or completed_at,
        "completed_at": completed_at if state["target_status"] == "account_available" else None,
        "data": _common._scrub(attempt_data),
    }


_CHECKPOINT_RANK = {value: index for index, value in enumerate(_common._REGISTRATION_CHECKPOINTS, 1)}


def _attempt_delta(locked, incoming, status):
    # 已锁行即原冲突更新所用的当前事实，先合并保护字段，再判断是否有实际变化。
    values = dict(incoming)
    if not values["email_snapshot"]:
        values.pop("email_snapshot")
    for field in ("account_id", "completed_at"):
        if values[field] is None:
            values.pop(field)
    if _CHECKPOINT_RANK.get(locked["checkpoint"], 0) >= _CHECKPOINT_RANK.get(values["checkpoint"], 0):
        values.pop("checkpoint")
    for field in ("remote_identity_state", "remote_account_state"):
        if (locked[field] == "confirmed" or values[field] in {"", "unknown"}
                or (locked[field] == "request_unknown" and values[field] == "not_started")):
            values.pop(field)
    if (locked["local_account_state"] in {"persisted", "saved"}
            and values["local_account_state"] in {"missing", "checkpoint_saved"}):
        values.pop("local_account_state")
    if locked["target_status"] == "deactivated" or (
        locked["target_status"] == "request_unknown" and (
            status not in {"success", "partial_success"}
            or values["target_status"] in {"not_created", "attention_required", "request_unknown"}
        )
    ):
        values.pop("target_status")
    data = values.pop("data")
    stamp = values.pop("updated_at")
    changes = {key: value for key, value in values.items() if value != locked[key]}
    previous = locked["data"]
    if not isinstance(previous, dict) or any(
        type(previous.get(key)) is not type(value) or previous.get(key) != value for key, value in data.items()
    ):
        # 保留注册域独立写入的键及历史非对象 JSONB 的拼接语义。
        changes["data"] = Attempt.data.op("||")(data)
    # 缺少来源时间的旧 Job 不因重放时钟推进而产生空写。
    if changes or (stamp is not None and stamp != locked["updated_at"]):
        changes["updated_at"] = stamp or _common._now()
    return changes


def _upsert_attempt_state(cur, *, root_job_id: int, job: dict, account: dict | None, locked=None) -> dict:
    """复用调用方按来源根键锁定的映射行，首建并发冲突后按同一键重新取锁。"""
    incoming = _incoming_attempt(root_job_id, job, account)
    if locked is None:
        values = {
            **incoming, "attempt_uuid": _common._uuid("attempt", root_job_id), "source_root_job_id": root_job_id,
            "created_at": _common._legacy_registration_timestamp(job.get("created_at")) or _common._now(),
            "updated_at": incoming["updated_at"] or _common._now(),
        }
        statement = insert(Attempt).values(**values).on_conflict_do_nothing(
            index_elements=[Attempt.source_root_job_id],
        ).returning(*columns(Attempt))
        created = orm.execute_rows(cur, statement)
        if created:
            return created[0]
        locked = orm.first(cur, Attempt, Attempt.source_root_job_id == root_job_id, lock=True)
    if not locked or locked["source_root_job_id"] != root_job_id:
        raise LookupError("注册 Attempt 与来源根任务不匹配")
    changes = _attempt_delta(locked, incoming, _common._status(job.get("status")))
    if not changes:
        return locked
    return orm.change(cur, Attempt, changes, Attempt.id == locked["id"], returning=True)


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
    return registration_cause_summary(row)


def registration_cause_summary(row):
    """同一快照产生投影和提交前的原因复核基线。"""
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
