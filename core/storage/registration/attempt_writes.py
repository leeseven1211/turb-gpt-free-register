"""创建注册 Attempt、关联作业并持久化已注册账号。"""

from __future__ import annotations

import json
import uuid
from contextlib import nullcontext
from core.storage import postgres as postgres_store, records as record_store
from core.storage.accounts import credentials
from core.storage.credential_fields import LIFECYCLE_COLUMNS

from core.storage import registration
from core.storage.orm.registration_entities import RegistrationFact as Attempt, RegistrationRun as Run
from core.storage.orm.record_entities import MODELS, AccountIdentity
from core.storage.orm.operation_commands import columns
from core.storage.registration import orm_facts as orm
from sqlalchemy import case, func, or_
from sqlalchemy.dialects.postgresql import insert


def create_attempt(
    email: str,
    *,
    email_source: str | None = None,
    root_job_id: int | None = None,
    attempt_uuid: str | None = None,
    driver: str | None = None,
    resume_policy: str | None = None,
    data: dict | None = None,
) -> dict:
    """Create an intent once; repeated calls for one root job return that intent."""
    registration.init()
    address = str(email or "").strip()
    if not address:
        raise ValueError("注册 Attempt 必须有 email")
    identifier = str(attempt_uuid or uuid.uuid4())
    now = registration._now()
    with registration._connect() as conn, conn.cursor() as cur:
        values = {
            'attempt_uuid': identifier, 'email_snapshot': address, 'email': address,
            'email_source': str(email_source or '').strip() or None, 'driver': str(driver or '').strip() or None,
            'resume_policy': str(resume_policy or '').strip() or None, 'checkpoint': 'created',
            'remote_identity_state': 'not_started', 'remote_account_state': 'not_started',
            'local_account_state': 'none', 'target_status': 'pending', 'created_at': now, 'updated_at': now,
            'data': registration._decode(registration._json(data or {})),
        }
        if root_job_id is not None:
            values.update(source_root_job_id=int(root_job_id), root_job_id=int(root_job_id))
        statement = insert(Attempt).values(**values)
        excluded = statement.excluded
        changes = {'updated_at': excluded.updated_at}
        if root_job_id is not None:
            changes.update({
                'email_snapshot': case((excluded.email_snapshot != '', excluded.email_snapshot), else_=Attempt.email_snapshot),
                'email': func.coalesce(func.nullif(excluded.email, ''), Attempt.email),
                **{key: func.coalesce(getattr(excluded, key), getattr(Attempt, key))
                   for key in ('email_source', 'driver', 'resume_policy')},
                'data': Attempt.data.op('||')(excluded.data),
                **{key: case((getattr(Attempt, key).in_(unknown), default), else_=getattr(Attempt, key))
                   for key, unknown, default in (
                       ('checkpoint', ['unknown', ''], 'created'),
                       ('remote_identity_state', ['unknown', ''], 'not_started'),
                       ('remote_account_state', ['unknown', ''], 'not_started'),
                       ('local_account_state', ['unknown', 'missing', ''], 'none'),
                       ('target_status', ['unknown', ''], 'pending'))},
            })
        statement = statement.on_conflict_do_update(
            index_elements=[Attempt.source_root_job_id if root_job_id is not None else Attempt.attempt_uuid],
            set_=changes).returning(Attempt.id)
        attempt_id = int(orm.execute_rows(cur, statement)[0]['id'])
        return registration._attempt_from_cursor(cur, attempt_id) or {}



def ensure_attempt_for_job(job_id: int, *, conn=None, data: dict | None = None) -> dict:
    """Link a legacy job to its root Attempt, preserving the Attempt on retries."""
    registration.init()
    own = conn is None
    with (registration._connect() if own else nullcontext(conn)) as active:
        with active.cursor() as cur:
            Job = MODELS["registration_jobs"]
            job = registration._row(orm.first(cur, Job, Job.id == int(job_id)))
            if not job:
                raise LookupError(f"注册任务不存在: {job_id}")
            if job.get("attempt_id"):
                attempt_id = int(job["attempt_id"])
                if data:
                    orm.change(cur, Attempt, {"data": Attempt.data.op("||")(registration._decode(registration._json(data))),
                                              "updated_at": registration._now()}, Attempt.id == attempt_id)
                attempt = registration._attempt_from_cursor(cur, attempt_id)
            else:
                root_id = int(job.get("root_job_id") or job_id)
                existing = orm.first(cur, Attempt, or_(Attempt.root_job_id == root_id, Attempt.source_root_job_id == root_id),
                                     fields=[Attempt.id], limit=1)
                if existing:
                    attempt_id = int(existing["id"])
                    # operation.py may have created a compatibility projection
                    # before this storage contract was installed.  Fill the new
                    # additive columns, but never rewind an advanced checkpoint.
                    orm.change(cur, Attempt, {
                        'root_job_id': func.coalesce(Attempt.root_job_id, root_id),
                        'email_snapshot': case((Attempt.email_snapshot == '', str(job.get('email') or '')), else_=Attempt.email_snapshot),
                        'email': func.coalesce(func.nullif(Attempt.email, ''), str(job.get('email') or '')),
                        'email_source': func.coalesce(Attempt.email_source, str(job.get('email_source') or '').strip() or None),
                        **{key: case((getattr(Attempt, key).in_(unknown), default), else_=getattr(Attempt, key))
                           for key, unknown, default in (
                               ('checkpoint', ['unknown', ''], 'created'),
                               ('remote_identity_state', ['unknown', ''], 'not_started'),
                               ('remote_account_state', ['unknown', ''], 'not_started'),
                               ('local_account_state', ['unknown', 'missing', ''], 'none'),
                               ('target_status', ['unknown', ''], 'pending'))},
                        'data': Attempt.data.op('||')(registration._decode(registration._json(data or {}))),
                        'updated_at': registration._now(),
                    }, Attempt.id == attempt_id)
                else:
                    now = registration._now()
                    statement = insert(Attempt).values(
                        attempt_uuid=str(uuid.uuid5(uuid.NAMESPACE_URL, f'turb-registration-attempt:{root_id}')),
                        source_root_job_id=root_id, root_job_id=root_id, email_snapshot=str(job.get('email') or ''),
                        email=str(job.get('email') or ''), email_source=str(job.get('email_source') or '').strip() or None,
                        checkpoint='created', remote_identity_state='not_started', remote_account_state='not_started',
                        local_account_state='none', target_status='pending', created_at=now, updated_at=now,
                        data=registration._decode(registration._json({'legacy_root_job_id': root_id, **dict(data or {})})),
                    )
                    statement = statement.on_conflict_do_update(index_elements=[Attempt.source_root_job_id],
                        set_={'updated_at': statement.excluded.updated_at}).returning(Attempt.id)
                    attempt_id = int(orm.execute_rows(cur, statement)[0]['id'])
                orm.change(cur, Job, {'attempt_id': attempt_id,
                    'updated_at': func.coalesce(Job.updated_at, registration._now().isoformat(timespec='seconds'))},
                    Job.id == int(job_id))
                attempt = registration._attempt_from_cursor(cur, attempt_id)
            return attempt or {}



def persist_core_account(
    attempt_id: int,
    *,
    access_token: str,
    account: dict | None = None,
    run_id: int | None = None,
    job_id: int | None = None,
    execution_id: str | None = None,
) -> dict:
    """Persist the core account immediately after Token acquisition, atomically."""
    token = str(access_token or "").strip()
    if not token:
        raise ValueError("核心账号落库需要 access_token")
    registration.init()
    payload = dict(account or {})
    session_info = registration._decode(payload.pop("chatgpt_session", None))
    # 兼容完整旧账号快照：旧 AT 的缓存不能跟随本次新 AT 保存。
    if not isinstance(session_info, dict) or str(session_info.get("accessToken") or "").strip() != token:
        session_info = None
    for key in list(payload):
        if (key == "email_invalid" or key.startswith("email_invalid_")
                or key in LIFECYCLE_COLUMNS or key in {"access_token", "token_expired", "token_expires_at"}):
            payload.pop(key)
    with registration._connect() as conn, conn.cursor() as cur:
        from core.storage.email.validity import facts_for_address, lock_email_validity

        lock_email_validity(conn, shared=True)
        attempt = registration._row(orm.first(cur, Attempt, Attempt.id == int(attempt_id), lock=True))
        if attempt is None:
            raise LookupError(f"注册 Attempt 不存在: {attempt_id}")
        current_checkpoint = str(attempt.get("checkpoint") or "created")
        if current_checkpoint not in registration.CHECKPOINT_RANK:
            current_checkpoint = "created"
        recovering_terminal = current_checkpoint in {"manual_reconcile", "failed"}
        if registration.CHECKPOINT_RANK[current_checkpoint] > registration.CHECKPOINT_RANK["core_persisted"] and not recovering_terminal:
            raise ValueError(f"核心账号落库不能倒退已完成的 checkpoint: {current_checkpoint}")
        email = str(payload.get("email") or attempt.get("email") or attempt.get("email_snapshot") or "").strip()
        if not email:
            raise ValueError("核心账号落库需要 email")
        if execution_id is not None or run_id is not None:
            registration._require_current_execution(cur, attempt, run_id=run_id, execution_id=execution_id, email=email)
        payload["email"] = email
        record_store.advisory_xact_lock(conn, f"registered-account:{email.lower()}")
        account_id = payload.get("id") or attempt.get("account_id")
        if recovering_terminal:
            # 失败终态不是已完成注册的证据。仅允许当前续跑以原身份拿到 Token
            # 后确认成功；普通进度上报仍不能倒退或清除历史失败断点。
            expected_email = str(attempt.get("email_snapshot") or attempt.get("email") or "").strip().casefold()
            private = registration.get_private_resume_context(int(attempt_id), email=email)
            private_resume = bool(not attempt.get("account_id") and private.get("password"))
            if (attempt.get("target_status") == "deactivated" or not expected_email
                    or email.casefold() != expected_email
                    or (attempt.get("email") and str(attempt["email"]).strip().casefold() != expected_email)
                    or (not private_resume and (not attempt.get("account_id") or str(account_id) != str(attempt["account_id"])))):
                raise ValueError("失败续跑的原账号或邮箱不匹配，不能确认注册成功")
            current_execution = str(execution_id or "").strip()
            if not current_execution or run_id is None:
                raise ValueError("失败续跑确认成功需要当前执行实例")
            run = registration._row(orm.first(cur, Run, Run.id == int(run_id))) or {}
            if (run.get("attempt_id") != int(attempt_id) or run.get("status") != "running"
                    or run.get("action_type") not in ({"registration", "registration_resume"} if private_resume else {"registration_resume"})
                    or run.get("execution_id") != current_execution
                    or (job_id is not None and run.get("job_id") != int(job_id))
                    or (attempt.get("active_execution_id") and attempt["active_execution_id"] != current_execution)):
                raise ValueError("失败续跑执行实例已变化，不能覆盖注册断点")
        if account_id is not None:
            existing = orm.first(cur, AccountIdentity, AccountIdentity.id == int(account_id))
            if recovering_terminal:
                saved_account = record_store.merge_row(record_store.ACCOUNTS, existing) or {}
                if (str(saved_account.get("email") or "").strip().casefold() != expected_email
                        or saved_account.get("deactivated") is True
                        or any(str(saved_account.get(key) or "").lower() == "deactivated"
                               for key in ("account_status", "codex_status", "codex_credential_state"))):
                    raise ValueError("原账号缺失、邮箱不匹配或已停用，不能确认注册成功")
            if existing is None:
                payload["id"] = int(account_id)
                payload.update(facts_for_address(email, source=str(payload.get("email_source") or ""), conn=conn))
                account_id = record_store.insert_row(record_store.ACCOUNTS, payload, conn=conn)
            else:
                if "extra_json" in payload:
                    current_account = record_store.merge_row(record_store.ACCOUNTS, existing) or {}
                    previous_extra = dict(registration._decode(current_account.get("extra_json")) or {})
                    previous_extra.update(dict(registration._decode(payload["extra_json"]) or {}))
                    payload["extra_json"] = json.dumps(previous_extra, ensure_ascii=False)
                record_store.patch_row(record_store.ACCOUNTS, int(account_id), payload, conn=conn)
        else:
            existing = record_store.get_row_by(record_store.ACCOUNTS, "email", email, conn=conn, lower=True, for_update=True)
            if existing is None:
                payload.update(facts_for_address(email, source=str(payload.get("email_source") or ""), conn=conn))
                account_id = record_store.upsert_row_by(record_store.ACCOUNTS, "email", payload, conn=conn)
            else:
                account_id = int(existing["id"])
                record_store.patch_row(record_store.ACCOUNTS, account_id, payload, conn=conn)
        if not credentials.save_session(
            int(account_id), token, session_info=session_info, expires_at=payload.get("expires_at"), conn=conn,
        ):
            raise RuntimeError("核心账号凭据保存失败")
        now = registration._now()
        orm.change(cur, Attempt, {
            'account_id': int(account_id), 'checkpoint': 'core_persisted', 'local_account_state': 'persisted',
            'remote_account_state': 'confirmed', 'remote_identity_state': 'confirmed',
            'target_status': 'account_available', 'updated_at': now, 'heartbeat_at': now,
            'completed_at': None, 'terminal_at': None,
            'active_execution_id': func.coalesce(str(execution_id or '').strip() or None, Attempt.active_execution_id),
        }, Attempt.id == int(attempt_id))
        registration._insert_event(
            cur, attempt_id=int(attempt_id), run_id=run_id, job_id=job_id, checkpoint="core_persisted",
            event_type="core_persisted", level="INFO", message="Token 后核心账号已落库",
            detail={"account_id": int(account_id), "email": email,
                    **({"recovered_checkpoint": current_checkpoint} if recovering_terminal else {})},
            execution_id=execution_id, event_uuid=None,
        )
        if job_id is not None:
            from core.storage.registration.job_source_writes import queue_job

            Job = MODELS["registration_jobs"]
            changed = orm.change(
                cur, Job, {"account_id": int(account_id), "attempt_id": int(attempt_id)},
                Job.id == int(job_id),
                or_(Job.account_id.is_distinct_from(int(account_id)), Job.attempt_id.is_distinct_from(int(attempt_id))),
            )
            if changed:
                queue_job(conn, int(job_id))
        saved = record_store.merge_row(record_store.ACCOUNTS, orm.first(cur, AccountIdentity, AccountIdentity.id == int(account_id)))
        return {"attempt": registration._attempt_from_cursor(cur, int(attempt_id)), "account": saved, "account_id": int(account_id)}
