"""为无 WebUI 的 Protocol/Roxy CLI 入口保留稳定的注册意图。"""
from __future__ import annotations

import uuid
import errno
import os
import socket

from core.storage import records as record_store
from core.storage import registration
from core.storage.orm.registration_entities import RegistrationFact as Attempt, RegistrationRun as Run
from core.storage.orm.record_entities import AccountIdentity
from core.storage.registration import orm_facts as orm
from sqlalchemy import case, cast, func, literal
from sqlalchemy.dialects.postgresql import JSONB


def _local_pid_exited(pid) -> bool:
    """仅 ESRCH 能证明本机旧进程已退出；权限不足或 PID 缺失不抢占。"""
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except OSError as exc:
        return exc.errno == errno.ESRCH
    return False


def _recover_exited_cli_run(cur, raw_attempt, *, entrypoint: str = "protocol_cli") -> None:
    """持有原 Attempt 锁，只收口具有本机归属且 PID 已退出的 CLI Run。"""
    for run in orm.rows(cur, Run, Run.attempt_id == int(raw_attempt['id']), Run.status == 'running', lock=True):
        data = dict(registration._decode(run.get("data")) or {})
        from core.operations.concurrency import current_execution
        from core.storage.operations import permits

        execution_key = str(data.get("execution_key") or "")
        current = current_execution()
        replaces_recovered_owner = bool(
            current is not None and current.execution_key == execution_key
            and current.execution_id != run.get("execution_id")
        )
        if execution_key and not replaces_recovered_owner and execution_key in permits.active_execution_keys(conn=cur.connection):
            # 许可仍在清理或核验中时，不能仅依据旧 PID 改写执行身份。
            continue
        if (run.get("job_id") is not None or data.get("entrypoint") != entrypoint
                or data.get("worker_host") != socket.gethostname()
                or not _local_pid_exited(run.get("worker_pid"))):
            continue
        private = dict(registration._decode(raw_attempt.get("private_context")) or {})
        unknown = private.get("password_state") in {"started", "confirmed"} or raw_attempt.get("remote_account_state") in {"request_unknown", "confirmed"}
        core_saved = raw_attempt.get("account_id") and raw_attempt.get("local_account_state") == "persisted"
        status = "partial_success" if core_saved else "request_unknown" if unknown else "interrupted"
        completed = registration._now()
        orm.change(cur, Run, {
            'status': status, 'completed_at': completed, 'heartbeat_at': None,
            'result_summary': func.coalesce(Run.result_summary, cast(literal('{}'), JSONB)).op('||')(
                cast(registration._decode(registration._json({'entrypoint': entrypoint,
                    'registration_success': bool(core_saved), 'postprocess_success': False,
                    'core_persisted': bool(core_saved), 'worker_recovered': True})), JSONB)),
            'error_code': 'cli_worker_exited', 'error_message': '本机旧 CLI 进程已退出，保留原意图继续执行',
        }, Run.id == int(run['id']), Run.status == 'running')
        orm.change(cur, Attempt, {
            'active_execution_id': case((Attempt.active_execution_id == literal(run.get('execution_id')), None),
                                        else_=Attempt.active_execution_id),
            'remote_account_state': case((Attempt.remote_account_state != 'confirmed',
                'request_unknown' if unknown and not core_saved else Attempt.remote_account_state), else_=Attempt.remote_account_state),
            'target_status': 'request_unknown' if unknown and not core_saved else Attempt.target_status,
            'updated_at': completed,
        }, Attempt.id == int(raw_attempt['id']))
        registration._insert_event(
            cur, attempt_id=int(raw_attempt["id"]), run_id=int(run["id"]), job_id=None,
            checkpoint=raw_attempt.get("checkpoint") or "created", event_type="cli_run_interrupted",
            level="WARNING", message="本机旧 CLI 进程已退出，保留原凭据等待同一意图恢复",
            detail={"run_id": int(run["id"]), "status": status}, execution_id=run.get("execution_id"),
            event_uuid=None,
        )


def prepare_attempt(
    email: str,
    *,
    email_source: str | None = None,
    entrypoint: str = "protocol_cli",
    driver: str = "protocol_oss_2",
) -> dict:
    """同邮箱 CLI 重跑复用原意图，已有其他任务链时停止而不猜测归属。"""
    address = str(email or "").strip()
    if not address:
        raise ValueError("CLI 注册缺少邮箱")
    source = str(entrypoint or "protocol_cli").strip() or "protocol_cli"
    from config.registration_drivers import normalize_registration_driver

    driver_name = normalize_registration_driver(driver or "protocol_oss_2")
    identifier_namespace = "protocol-cli" if source == "protocol_cli" else source
    identifier = str(uuid.uuid5(uuid.NAMESPACE_URL, f"turb:{identifier_namespace}:" + address.casefold()))
    registration.init()
    blocked_reason = None
    with registration._connect() as conn, conn.cursor() as cur:
        record_store.advisory_xact_lock(conn, "protocol-cli:" + address.casefold())
        candidates = orm.rows(cur, Attempt, func.lower(Attempt.email_snapshot) == func.lower(address),
                              order=(Attempt.id.desc(),), lock=True)
        if any(row["attempt_uuid"] != identifier for row in candidates):
            raise RuntimeError("此邮箱已有注册任务链，请从原任务继续执行")
        if candidates:
            existing = candidates[0]
            existing_source = str(existing.get("email_source") or "").strip().lower()
            requested_source = str(email_source or "").strip().lower()
            if existing_source and requested_source and existing_source != requested_source:
                raise RuntimeError("原注册 Attempt 的邮箱来源不一致，拒绝切换来源")
            existing_driver = str(existing.get("driver") or "").strip().lower()
            requested_driver = driver_name.lower()
            if (existing_driver and requested_driver
                    and normalize_registration_driver(existing_driver) != normalize_registration_driver(requested_driver)):
                raise RuntimeError("原注册 Attempt 的驱动不一致，拒绝切换驱动")
            _recover_exited_cli_run(cur, candidates[0], entrypoint=source)
            attempt = registration._row(candidates[0])
            if attempt.get("account_id") and attempt.get("local_account_state") == "persisted":
                blocked_reason = "此邮箱的核心账号已保存，请使用账号后处理入口"
            elif attempt.get("target_status") in {"deactivated", "completed"}:
                blocked_reason = "此邮箱注册意图已结束，拒绝重复注册"
            else:
                return attempt
        else:
            if orm.first(cur, AccountIdentity, func.lower(AccountIdentity.email) == func.lower(address),
                         fields=[AccountIdentity.id], limit=1):
                raise RuntimeError('此邮箱已有账号记录，请使用原账号恢复入口')
            saved = orm.add(cur, Attempt, {
                'attempt_uuid': identifier, 'email_snapshot': address, 'email': address,
                'email_source': email_source, 'driver': driver_name,
                'data': registration._decode(registration._json({'entrypoint': source, 'driver': driver_name})),
            })
            return registration._row(saved)
    # 恢复收口先提交，再拒绝重复注册；在事务内抛错会回滚旧 Run 的收口。
    raise RuntimeError(blocked_reason)
