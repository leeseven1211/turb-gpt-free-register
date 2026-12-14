"""创建注册 Attempt、关联作业并持久化已注册账号。"""

from __future__ import annotations

import json
import uuid
from contextlib import nullcontext
from core.storage import postgres as postgres_store, records as record_store
from core.storage.accounts import credentials
from core.storage.credential_fields import LIFECYCLE_COLUMNS

from core.storage import registration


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
        if root_job_id is not None:
            cur.execute(
                f"""
                INSERT INTO {registration._table('registration_attempts')} (
                    attempt_uuid, source_root_job_id, root_job_id, email_snapshot, email,
                    email_source, driver, resume_policy, checkpoint,
                    remote_identity_state, remote_account_state, local_account_state,
                    target_status, created_at, updated_at, data
                ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'created','not_started','not_started','none','pending',%s,%s,%s::jsonb)
                ON CONFLICT (source_root_job_id) DO UPDATE SET
                    email_snapshot=CASE WHEN EXCLUDED.email_snapshot<>'' THEN EXCLUDED.email_snapshot ELSE {registration._table('registration_attempts')}.email_snapshot END,
                    email=COALESCE(NULLIF(EXCLUDED.email,''), {registration._table('registration_attempts')}.email),
                    email_source=COALESCE(EXCLUDED.email_source, {registration._table('registration_attempts')}.email_source),
                    driver=COALESCE(EXCLUDED.driver, {registration._table('registration_attempts')}.driver),
                    resume_policy=COALESCE(EXCLUDED.resume_policy, {registration._table('registration_attempts')}.resume_policy),
                    data={registration._table('registration_attempts')}.data || EXCLUDED.data,
                    updated_at=EXCLUDED.updated_at,
                    checkpoint=CASE WHEN {registration._table('registration_attempts')}.checkpoint IN ('unknown','') THEN 'created' ELSE {registration._table('registration_attempts')}.checkpoint END,
                    remote_identity_state=CASE WHEN {registration._table('registration_attempts')}.remote_identity_state IN ('unknown','') THEN 'not_started' ELSE {registration._table('registration_attempts')}.remote_identity_state END,
                    remote_account_state=CASE WHEN {registration._table('registration_attempts')}.remote_account_state IN ('unknown','') THEN 'not_started' ELSE {registration._table('registration_attempts')}.remote_account_state END,
                    local_account_state=CASE WHEN {registration._table('registration_attempts')}.local_account_state IN ('unknown','missing','') THEN 'none' ELSE {registration._table('registration_attempts')}.local_account_state END,
                    target_status=CASE WHEN {registration._table('registration_attempts')}.target_status IN ('unknown','') THEN 'pending' ELSE {registration._table('registration_attempts')}.target_status END
                RETURNING id
                """,
                (identifier, int(root_job_id), int(root_job_id), address, address,
                 str(email_source or "").strip() or None, str(driver or "").strip() or None,
                 str(resume_policy or "").strip() or None, now, now, registration._json(data or {})),
            )
        else:
            cur.execute(
                f"""
                INSERT INTO {registration._table('registration_attempts')} (
                    attempt_uuid, email_snapshot, email, email_source, driver, resume_policy,
                    checkpoint, remote_identity_state, remote_account_state, local_account_state,
                    target_status, created_at, updated_at, data
                ) VALUES (%s,%s,%s,%s,%s,%s,'created','not_started','not_started','none','pending',%s,%s,%s::jsonb)
                ON CONFLICT (attempt_uuid) DO UPDATE SET updated_at=EXCLUDED.updated_at
                RETURNING id
                """,
                (identifier, address, address, str(email_source or "").strip() or None,
                 str(driver or "").strip() or None, str(resume_policy or "").strip() or None,
                 now, now, registration._json(data or {})),
            )
        attempt_id = int(cur.fetchone()["id"])
        return registration._attempt_from_cursor(cur, attempt_id) or {}



def ensure_attempt_for_job(job_id: int, *, conn=None, data: dict | None = None) -> dict:
    """Link a legacy job to its root Attempt, preserving the Attempt on retries."""
    registration.init()
    own = conn is None
    with (registration._connect() if own else nullcontext(conn)) as active:
        with active.cursor() as cur:
            cur.execute(f"SELECT * FROM {registration._table('registration_jobs')} WHERE id=%s", (int(job_id),))
            job = registration._row(cur.fetchone())
            if not job:
                raise LookupError(f"注册任务不存在: {job_id}")
            if job.get("attempt_id"):
                attempt_id = int(job["attempt_id"])
                if data:
                    cur.execute(
                        f"UPDATE {registration._table('registration_attempts')} SET data=data || %s::jsonb, updated_at=%s WHERE id=%s",
                        (registration._json(data), registration._now(), attempt_id),
                    )
                attempt = registration._attempt_from_cursor(cur, attempt_id)
            else:
                root_id = int(job.get("root_job_id") or job_id)
                cur.execute(
                    f"SELECT id FROM {registration._table('registration_attempts')} WHERE root_job_id=%s OR source_root_job_id=%s LIMIT 1",
                    (root_id, root_id),
                )
                existing = cur.fetchone()
                if existing:
                    attempt_id = int(existing["id"])
                    # operation.py may have created a compatibility projection
                    # before this storage contract was installed.  Fill the new
                    # additive columns, but never rewind an advanced checkpoint.
                    cur.execute(
                        f"""
                    UPDATE {registration._table('registration_attempts')}
                        SET root_job_id=COALESCE(root_job_id,%s),
                            email_snapshot=CASE WHEN email_snapshot='' THEN %s ELSE email_snapshot END,
                            email=COALESCE(NULLIF(email,''),%s),
                            email_source=COALESCE(email_source,%s),
                            checkpoint=CASE WHEN checkpoint IN ('unknown','') THEN 'created' ELSE checkpoint END,
                            remote_identity_state=CASE WHEN remote_identity_state IN ('unknown','') THEN 'not_started' ELSE remote_identity_state END,
                            remote_account_state=CASE WHEN remote_account_state IN ('unknown','') THEN 'not_started' ELSE remote_account_state END,
                            local_account_state=CASE WHEN local_account_state IN ('unknown','missing','') THEN 'none' ELSE local_account_state END,
                            target_status=CASE WHEN target_status IN ('unknown','') THEN 'pending' ELSE target_status END,
                            data={registration._table('registration_attempts')}.data || %s::jsonb,
                            updated_at=%s
                        WHERE id=%s
                        """,
                        (root_id, str(job.get("email") or ""), str(job.get("email") or ""),
                         str(job.get("email_source") or "").strip() or None, registration._json(data or {}), registration._now(), attempt_id),
                    )
                else:
                    now = registration._now()
                    cur.execute(
                        f"""
                        INSERT INTO {registration._table('registration_attempts')} (
                            attempt_uuid, source_root_job_id, root_job_id, email_snapshot, email,
                            email_source, checkpoint, remote_identity_state, remote_account_state,
                            local_account_state, target_status, created_at, updated_at, data
                        ) VALUES (%s,%s,%s,%s,%s,%s,'created','not_started','not_started','none','pending',%s,%s,%s::jsonb)
                        ON CONFLICT (source_root_job_id) DO UPDATE SET updated_at=EXCLUDED.updated_at
                        RETURNING id
                        """,
                        (str(uuid.uuid5(uuid.NAMESPACE_URL, f"turb-registration-attempt:{root_id}")),
                         root_id, root_id, str(job.get("email") or ""), str(job.get("email") or ""),
                         str(job.get("email_source") or "").strip() or None, now, now,
                         registration._json({"legacy_root_job_id": root_id, **dict(data or {})})),
                    )
                    attempt_id = int(cur.fetchone()["id"])
                cur.execute(
                    f"UPDATE {registration._table('registration_jobs')} SET attempt_id=%s, updated_at=COALESCE(updated_at, %s) WHERE id=%s",
                    (attempt_id, registration._now().isoformat(timespec="seconds"), int(job_id)),
                )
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
        cur.execute(f"SELECT * FROM {registration._table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        attempt = registration._row(cur.fetchone())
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
            cur.execute(f"SELECT * FROM {registration._table('registration_runs')} WHERE id=%s", (int(run_id),))
            run = registration._row(cur.fetchone()) or {}
            if (run.get("attempt_id") != int(attempt_id) or run.get("status") != "running"
                    or run.get("action_type") not in ({"registration", "registration_resume"} if private_resume else {"registration_resume"})
                    or run.get("execution_id") != current_execution
                    or (job_id is not None and run.get("job_id") != int(job_id))
                    or (attempt.get("active_execution_id") and attempt["active_execution_id"] != current_execution)):
                raise ValueError("失败续跑执行实例已变化，不能覆盖注册断点")
        if account_id is not None:
            cur.execute(
                f"SELECT * FROM {postgres_store.qualified(record_store.ACCOUNTS.name)} WHERE id=%s",
                (int(account_id),),
            )
            existing = cur.fetchone()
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
        cur.execute(
            f"""
            UPDATE {registration._table('registration_attempts')}
            SET account_id=%s, checkpoint='core_persisted', local_account_state='persisted',
                remote_account_state='confirmed', remote_identity_state='confirmed',
                target_status='account_available', updated_at=%s, heartbeat_at=%s,
                completed_at=NULL, terminal_at=NULL,
                active_execution_id=COALESCE(%s, active_execution_id)
            WHERE id=%s
            """,
            (int(account_id), now, now, str(execution_id or "").strip() or None, int(attempt_id)),
        )
        registration._insert_event(
            cur, attempt_id=int(attempt_id), run_id=run_id, job_id=job_id, checkpoint="core_persisted",
            event_type="core_persisted", level="INFO", message="Token 后核心账号已落库",
            detail={"account_id": int(account_id), "email": email,
                    **({"recovered_checkpoint": current_checkpoint} if recovering_terminal else {})},
            execution_id=execution_id, event_uuid=None,
        )
        if job_id is not None:
            cur.execute(f"UPDATE {registration._table('registration_jobs')} SET account_id=%s, attempt_id=%s WHERE id=%s", (int(account_id), int(attempt_id), int(job_id)))
        cur.execute(
            f"SELECT * FROM {postgres_store.qualified(record_store.ACCOUNTS.name)} WHERE id=%s",
            (int(account_id),),
        )
        saved = record_store.merge_row(record_store.ACCOUNTS, cur.fetchone())
        return {"attempt": registration._attempt_from_cursor(cur, int(attempt_id)), "account": saved, "account_id": int(account_id)}
