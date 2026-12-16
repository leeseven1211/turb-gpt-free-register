"""账号令牌元数据和会话的写入。"""
from __future__ import annotations

import json
import time

from psycopg.errors import LockNotAvailable
from sqlalchemy import select

from core.storage.orm.record_entities import record_model
from core.storage.orm.record_statements import ROW_VERSION
from core.storage.orm.session import orm_session

from core.storage import records as record_store
from core.storage._common import (
    _locked_row_by_email,
    _now,
)
from core.storage.accounts import credentials
from core.storage.accounts.credential_writes import _account_extra


def update_account_token_metadata(acc_id: int, access_token: str) -> bool:
    """只同步当前 AT 的 JWT 到期信息，不改动账号状态或 Token 内容。"""
    return credentials.sync_metadata(int(acc_id), access_token)


def update_account_session(
    email: str,
    access_token: str,
    *,
    expires_at: str | None = None,
    chatgpt_session: dict | None = None,
) -> bool:
    """保存重新登录取得的新 ChatGPT 会话，并把注册检查点推进到已注册。

    账号配置补跑过去只在浏览器里取得 session，却没有写回本地，导致任务显示成功而
    账号仍无 Token。这里作为所有账号级重新登录的统一收口，保留原密码/2FA 信息，
    只更新会话字段和注册检查点。
    """
    normalized_email = str(email or "").strip()
    normalized_token = str(access_token or "").strip()
    if not normalized_email or not normalized_token:
        return False
    from core.storage.operations.account_projection_pending import prepare

    prepare()
    with record_store.transaction() as conn:
        row = _locked_row_by_email(conn, record_store.ACCOUNTS, normalized_email)
        if row is None:
            return False
        account_id = int(row["id"])
        extra = _account_extra(row)
        extra["registration_checkpoint"] = "registered"
        extra.pop("registration_pending_reason", None)
        saved = credentials.save_session(
            account_id, normalized_token, expires_at=expires_at,
            session_info=chatgpt_session, conn=conn,
        )
        if not saved:
            raise RuntimeError("账号会话凭据写回失败")
        changed = record_store.patch_row(record_store.ACCOUNTS, account_id, {
            "extra_json": json.dumps(extra, ensure_ascii=False), "updated_at": _now(),
        }, conn=conn)
        if not changed:
            raise RuntimeError("账号会话检查点写回失败")
        from core.storage.operations.projection_account import _enqueue_account_source

        _enqueue_account_source(conn, kind="account", source_id=account_id)
    try:
        _sync_session_jobs({**saved, "extra_json": extra}, normalized_email)
    except Exception as exc:
        import logging

        logging.getLogger(__name__).warning("账号会话投影同步未完成，账号 %s，异常类型 %s", account_id, type(exc).__name__)
    return changed


def _session_job_projections(account_id: int, email: str) -> list[dict]:
    """只关联本次命中的历史作业，免去逐个读取任务详情和完整进度。"""
    from sqlalchemy import Text, and_, cast, func, or_, select

    from core.storage.operations import common, schema
    from core.storage.orm.operation_commands import rows
    from core.storage.orm.operation_entities import OperationRun, OperationTask, RegistrationAttempt
    from core.storage.orm.record_entities import record_model

    schema.init_operation_schema()
    job = record_model(record_store.JOBS, schema="record")
    statement = select(
        job.id, job.status, job.account_id.label("source_account_id"),
        job.job_config_password_enabled, job.job_config_plan_check_enabled,
        job.job_config_twofa_enabled, job.job_config_codex_enabled,
        OperationRun.id.label("run_id"), OperationRun.status.label("run_status"),
        OperationTask.last_run_id, OperationTask.account_id, OperationTask.email_snapshot,
        OperationTask.next_actions, OperationTask.target_status,
        RegistrationAttempt.account_id.label("attempt_account_id"),
        RegistrationAttempt.target_status.label("attempt_target"), RegistrationAttempt.checkpoint,
        RegistrationAttempt.remote_account_state, RegistrationAttempt.remote_identity_state,
        RegistrationAttempt.local_account_state,
    ).select_from(job).outerjoin(
        OperationRun, and_(OperationRun.source_system == "registration_jobs", OperationRun.source_id == cast(job.id, Text)),
    ).outerjoin(
        OperationTask, OperationTask.id == OperationRun.task_id,
    ).outerjoin(
        RegistrationAttempt, RegistrationAttempt.id == OperationTask.attempt_id,
    ).where(or_(job.account_id == account_id, func.lower(job.email) == func.lower(email))).order_by(job.id)
    with common._connect() as conn:
        return rows(conn, statement)


def _needs_session_sync(job: dict, account: dict, state: dict) -> bool:
    from core.storage.operations import common
    from core.storage.operations.projection_registration_attempt import _next_registration_actions

    # 缺失的历史 Run 必须逐个补齐。已存在的旧 Run 不能替当前 Run 更新任务快照。
    status = common._status(job["status"])
    if not job["run_id"] or job["run_status"] != status or not job["last_run_id"]:
        return True
    if job["last_run_id"] != job["run_id"]:
        return False
    # 别的账号拥有该来源时沿用原作业的账号绑定，不能用同邮箱的新账号替换它。
    if job["source_account_id"] not in (None, account["id"]) and job["source_account_id"] == job["account_id"]:
        return False
    target = state["target_status"]
    if job["attempt_target"] == "deactivated":
        target = "deactivated"
    elif job["attempt_target"] == "request_unknown" and status not in {"success", "partial_success"}:
        target = "request_unknown"
    if (job["account_id"] != account["id"] or job["attempt_account_id"] != account["id"]
            or job["email_snapshot"] != account["email"]
            or job["target_status"] != target or job["attempt_target"] != target
            or any(job[key] != state[key] for key in (
                "remote_account_state", "remote_identity_state", "local_account_state",
            ))):
        return True
    checkpoints = common._REGISTRATION_CHECKPOINTS
    if job["checkpoint"] not in checkpoints or checkpoints.index(job["checkpoint"]) < checkpoints.index(state["checkpoint"]):
        return True
    snapshot = {key: job[f"job_config_{key}"] for key in (
        "password_enabled", "plan_check_enabled", "twofa_enabled", "codex_enabled",
    )}
    return job["next_actions"] != _next_registration_actions({**job, "config_snapshot": snapshot}, account, target)


def _project_session_jobs(account: dict, email: str) -> None:
    from core.storage import db_legacy
    from core.storage.operations import common

    account_id = int(account["id"])
    try:
        state = common._account_state(account)
        jobs = _session_job_projections(account_id, email)
        selected = [job["id"] for job in jobs if _needs_session_sync(job, account, state)]
    except Exception as exc:
        # 兼容表尚未就绪时仍由原桥接入口独立捕获单个作业的投影异常。
        db_legacy.logger.warning("账号会话投影预检失败，回退逐作业同步，异常类型 %s", type(exc).__name__)
        jobs = record_store.list_rows(
            record_store.JOBS, where='"account_id"=%s OR lower("email")=lower(%s)',
            params=(account_id, email), order_by="id",
        )
        selected = [job["id"] for job in jobs]
    # 兼容桥会吞掉单作业错误，直接调用原投影入口才能准确决定是否确认待办。
    from core import operation_task_store

    failed = False
    for job_id in selected:
        try:
            operation_task_store.sync_registration_job(int(job_id))
        except Exception as exc:
            db_legacy.logger.warning("会话投影作业 %s 同步失败，异常类型 %s", job_id, type(exc).__name__)
            failed = True
    if failed:
        raise RuntimeError("账号会话关联任务尚未全部投影")


class _SessionSourceChanged(RuntimeError):
    """账号在关联任务投影期间换代，旧预检不能确认来源待办。"""


def _session_pending(conn, account_id):
    from core.storage import postgres, registration
    from core.storage.operations import common
    from core.storage.registration import projection_pending

    ready = f"{postgres.database_url()}::{postgres.schema_name()}"
    if common._schema_name() != postgres.schema_name() or registration._READY_KEY != ready:
        return []
    return projection_pending.list_source_pending(conn, 'account', account_id)


def _confirm_session_source(conn, account, pending):
    model = record_model(record_store.ACCOUNTS)
    statement = select(model.id, ROW_VERSION).where(model.id == account['id']).with_for_update(nowait=True)
    with orm_session(conn) as session:
        current = session.execute(statement).first()
    if not current or current[1] != account['__record_version']:
        raise _SessionSourceChanged('账号来源在关联任务投影期间已变化')
    if pending:
        from core.storage.registration import projection_pending

        projection_pending.ack(conn, [row['id'] for row in pending])


def _sync_session_jobs(account: dict, email: str) -> None:
    """读取账号当前事实，投影完成与无变化确认都受来源版本保护。"""
    account_id = int(account['id'])
    for attempt in range(6):
        try:
            with record_store.transaction() as conn:
                current = record_store.get_row(record_store.ACCOUNTS, account_id, conn=conn, include_version=True)
                pending = _session_pending(conn, account_id)
            if current is None:
                return
            _project_session_jobs(current, email)
            current_email = str(current.get('email') or '').strip()
            if current_email.lower() != email.lower():
                _project_session_jobs(current, current_email)
            with record_store.transaction() as conn:
                _confirm_session_source(conn, current, pending)
            return
        except (LockNotAvailable, _SessionSourceChanged):
            if attempt == 5:
                raise
            time.sleep(0.01 * (attempt + 1))


def _replay_session_projection(account_id: int) -> None:
    """补偿只读取账号当前事实，不存储或重放旧会话凭据。"""
    account = record_store.get_row(record_store.ACCOUNTS, int(account_id))
    if account:
        _sync_session_jobs(account, str(account.get("email") or "").strip())


def sync_account_token_metadata(items: list[tuple[int, str]]) -> int:
    """批量回填 AT 到期信息，只 patch 仍持有该 Token 的目标账号。"""
    from core.accounts.plans.client import token_claims

    tokens = {int(acc_id): str(token or "").strip() for acc_id, token in items if str(token or "").strip()}
    changed = 0
    for acc_id, token in tokens.items():
        row = record_store.get_row(record_store.ACCOUNTS, acc_id)
        if row is None or str(row.get("access_token") or "").strip() != token:
            continue
        claims = token_claims(token)
        if (row.get("token_expires_at") == claims.get("token_expires_at")
                and row.get("token_expired") == claims.get("token_expired")
                and row.get("token_metadata_revision") == row.get("token_revision")):
            continue
        changed += bool(credentials.sync_metadata(acc_id, token))
    return changed
