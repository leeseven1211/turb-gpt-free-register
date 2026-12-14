"""注册恢复所需的浏览器、密码与双重认证事实。"""

from __future__ import annotations

import json
import math
from ipaddress import ip_address
from pathlib import Path
from urllib.parse import urlsplit
from core.storage import records as record_store

from core.storage import registration


def _require_current_execution(cur, attempt: dict, *, run_id, execution_id, email: str) -> None:
    """凭据写入必须来自持有原身份的当前执行实例。"""
    execution = str(execution_id or "").strip()
    expected = str(attempt.get("email_snapshot") or attempt.get("email") or "").strip()
    if not execution or run_id is None or not expected or expected.casefold() != email.casefold():
        raise ValueError("注册凭据写入缺少原邮箱或当前执行实例")
    cur.execute(f"SELECT * FROM {registration._table('registration_runs')} WHERE id=%s", (int(run_id),))
    run = registration._row(cur.fetchone()) or {}
    if (run.get("attempt_id") != int(attempt["id"]) or run.get("status") != "running"
            or run.get("execution_id") != execution
            or (attempt.get("active_execution_id") and attempt["active_execution_id"] != execution)):
        raise ValueError("注册执行实例已变化，拒绝写入凭据")



def get_private_resume_context(attempt_id: int, *, email: str) -> dict:
    """只向内部恢复入口返回同一邮箱的私有上下文。"""
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT email_snapshot, email, private_context FROM {registration._table('registration_attempts')} WHERE id=%s", (int(attempt_id),))
        row = cur.fetchone() or {}
        expected = str(row.get("email_snapshot") or row.get("email") or "").strip()
        if not expected or expected.casefold() != str(email).strip().casefold():
            raise ValueError("恢复凭据的原邮箱不匹配")
        return dict(registration._decode(row.get("private_context")) or {})



def _browser_resume_connection(*, profile_id, debugger_address, driver_path, otp_after_ts) -> dict:
    """只接受本机连接元数据，不保留浏览器服务的完整返回内容。"""
    profile = str(profile_id or "").strip()
    address = str(debugger_address or "").strip()
    path = str(driver_path or "").strip()
    if not profile or any(ord(char) < 32 for char in profile):
        raise ValueError("保留浏览器缺少有效的环境标识")
    if (not address or any(char in address for char in "/@?#\\")
            or any(char.isspace() for char in address)):
        raise ValueError("保留浏览器调试地址必须是本机 host:port")
    try:
        parsed = urlsplit(f"//{address}")
        host = parsed.hostname or ""
        port = parsed.port
        local = host.casefold() == "localhost" or ip_address(host).is_loopback
        if not local or not port or not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        raise ValueError("保留浏览器调试地址必须是本机 host:port") from None
    if path and (not Path(path).is_absolute() or any(ord(char) < 32 for char in path)):
        raise ValueError("保留浏览器驱动地址必须是本机绝对路径")
    timestamp = None
    if otp_after_ts is not None:
        try:
            timestamp = float(otp_after_ts)
        except (TypeError, ValueError, OverflowError):
            raise ValueError("保留浏览器验证码时间必须是有限的非负时间") from None
        if isinstance(otp_after_ts, bool) or not math.isfinite(timestamp) or timestamp < 0:
            raise ValueError("保留浏览器验证码时间必须是有限的非负时间")
    return {
        "profile_id": profile, "debugger_address": address,
        "driver_path": path, "otp_after_ts": timestamp,
    }



def save_browser_resume_context(
    attempt_id: int, *, email: str, run_id: int, execution_id: str, job_id: int,
    profile_id: str, debugger_address: str, driver_path: str = "", otp_after_ts=None,
) -> dict:
    """在原 Attempt 内保存窗口连接，使无账号的失败任务也能跨进程续跑。"""
    connection = registration._browser_resume_connection(
        profile_id=profile_id, debugger_address=debugger_address,
        driver_path=driver_path, otp_after_ts=otp_after_ts,
    )
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {registration._table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        raw = cur.fetchone()
        attempt = registration._row(raw)
        if attempt is None:
            raise LookupError("注册 Attempt 不存在")
        address = str(email or "").strip()
        registration._require_current_execution(cur, attempt, run_id=run_id, execution_id=execution_id, email=address)
        cur.execute(f"SELECT job_id FROM {registration._table('registration_runs')} WHERE id=%s", (int(run_id),))
        run = cur.fetchone() or {}
        if run.get("job_id") != int(job_id):
            raise ValueError("保留浏览器连接的执行任务不匹配")
        root_id = int(attempt.get("root_job_id") or attempt.get("source_root_job_id") or 0)
        if not root_id or any(
            value is not None and int(value) != root_id
            for value in (attempt.get("root_job_id"), attempt.get("source_root_job_id"))
        ):
            raise ValueError("保留浏览器连接的原任务链不匹配")
        current_id = int(job_id)
        visited = set()
        while current_id not in visited:
            visited.add(current_id)
            cur.execute(
                f"SELECT id, attempt_id, email, root_job_id, parent_job_id, job_type "
                f"FROM {registration._table('registration_jobs')} WHERE id=%s", (current_id,),
            )
            job = cur.fetchone() or {}
            if (job.get("attempt_id") != int(attempt_id)
                    or str(job.get("email") or "").strip().casefold() != address.casefold()
                    or str(job.get("job_type") or "") not in {"registration", "registration_resume"}
                    or int(job.get("root_job_id") or current_id) != root_id):
                raise ValueError("保留浏览器连接的原任务身份不匹配")
            if current_id == root_id:
                if job.get("parent_job_id") is not None:
                    raise ValueError("保留浏览器连接的原任务链不匹配")
                break
            if not job.get("parent_job_id"):
                raise ValueError("保留浏览器连接的原任务链不匹配")
            current_id = int(job["parent_job_id"])
        else:
            raise ValueError("保留浏览器连接的原任务链不匹配")
        connection.update({"job_id": int(job_id), "root_job_id": root_id, "run_id": int(run_id)})
        private = dict(registration._decode(raw.get("private_context")) or {})
        private["retained_browser"] = connection
        cur.execute(
            f"UPDATE {registration._table('registration_attempts')} SET private_context=%s::jsonb, updated_at=%s WHERE id=%s",
            (json.dumps(private, ensure_ascii=False), registration._now(), int(attempt_id)),
        )
        return connection



def has_unresolved_submission_facts(attempt_id: int) -> bool:
    """只返回提交围栏是否仍未收口，不向任务投影暴露私有事实。"""
    from core.auth.browser.browser_submission import unresolved_submission_ids

    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT private_context FROM {registration._table('registration_attempts')} WHERE id=%s",
            (int(attempt_id),),
        )
        row = cur.fetchone() or {}
    private = dict(registration._decode(row.get("private_context")) or {})
    return bool(unresolved_submission_ids(private.get("submission_facts") or []))



def save_password_checkpoint(attempt_id: int, *, email: str, password: str, state: str,
                             run_id: int, execution_id: str, job_id=None, account: dict | None = None) -> dict:
    """原密码在远端请求前保存；确认后才建立待验证账号。"""
    if state not in {"prepared", "started", "confirmed"} or not str(password or "").strip():
        raise ValueError("密码检查点状态或凭据不完整")
    registration.init()
    record_store.init()
    with registration._connect() as conn, conn.cursor() as cur:
        from core.storage.email.validity import facts_for_address, lock_email_validity

        lock_email_validity(conn, shared=True)
        cur.execute(f"SELECT * FROM {registration._table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        raw = cur.fetchone()
        attempt = registration._row(raw)
        if attempt is None:
            raise LookupError("注册 Attempt 不存在")
        registration._require_current_execution(cur, attempt, run_id=run_id, execution_id=execution_id, email=email)
        private = dict(registration._decode(raw.get("private_context")) or {})
        if private.get("password") and private["password"] != password:
            raise ValueError("原 Attempt 已有保存密码，拒绝替换")
        order = {"prepared": 0, "started": 1, "confirmed": 2}
        prior = str(private.get("password_state") or "prepared")
        if order.get(prior, 0) > order[state]:
            state = prior
        private.update({"password": password, "password_state": state})
        account_id = attempt.get("account_id")
        if state == "confirmed" and account is not None:
            record_store.advisory_xact_lock(conn, f"registered-account:{email.lower()}")
            existing = record_store.get_row_by(record_store.ACCOUNTS, "email", email, conn=conn, lower=True, for_update=True)
            if existing and str(existing.get("access_token") or "").strip():
                raise ValueError("同邮箱账号已有 Token，拒绝降级为待验证状态")
            extra = registration._decode((existing or {}).get("extra_json")) or {}
            extra.update({"account_password": password, "account_password_state": "candidate",
                          "registration_checkpoint": "email_verification_pending",
                          "registration_pending_reason": "email_otp_pending"})
            payload = {**dict(account), "email": email, "extra_json": json.dumps(extra, ensure_ascii=False)}
            payload.pop("access_token", None)
            for key in list(payload):
                if key == "email_invalid" or key.startswith("email_invalid_"):
                    payload.pop(key)
            if existing:
                account_id = int(existing["id"])
                record_store.patch_row(record_store.ACCOUNTS, account_id, payload, conn=conn)
            else:
                payload.update(facts_for_address(email, source=str(payload.get("email_source") or ""), conn=conn))
                account_id = record_store.upsert_row_by(record_store.ACCOUNTS, "email", payload, conn=conn)
            from core.storage.accounts.credentials import save_session

            save_session(account_id, "", conn=conn)
        checkpoint = {"prepared": "auth_started", "started": "password_request_started", "confirmed": "password_confirmed"}[state]
        current = str(attempt.get("checkpoint") or "created")
        if registration.CHECKPOINT_RANK.get(current, 0) > registration.CHECKPOINT_RANK[checkpoint]:
            checkpoint = current
        data = dict(attempt.get("data") or {})
        data.update({"has_password": True, "password_state": state})
        # confirmed 兼容旧的请求回执名；没有 Token 时密码仍然只是恢复候选。
        data["account_password_state"] = "candidate"
        cur.execute(f"UPDATE {registration._table('registration_attempts')} SET private_context=%s::jsonb, data=%s::jsonb, checkpoint=%s, account_id=%s, updated_at=%s WHERE id=%s",
                    (json.dumps(private), json.dumps(data), checkpoint, account_id, registration._now(), int(attempt_id)))
        if state == "confirmed":
            cur.execute(f"UPDATE {registration._table('registration_attempts')} SET remote_identity_state='confirmed' WHERE id=%s", (int(attempt_id),))
        registration._insert_event(cur, attempt_id=int(attempt_id), run_id=run_id, job_id=job_id, checkpoint=checkpoint,
                      event_type=f"credential_{state}", level="INFO", message="原密码恢复检查点已保存",
                      detail={"phase": state}, execution_id=execution_id, event_uuid=None)
        return {"account_id": account_id, "state": state}



def save_totp_checkpoint(attempt_id: int, *, email: str, secret: str, confirmed: bool,
                         run_id: int, execution_id: str) -> None:
    """激活前保存待确认密钥；只有激活响应成功才更新启用凭据。"""
    if not str(secret or "").strip():
        raise ValueError("2FA 检查点缺少密钥")
    registration.init()
    record_store.init()
    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {registration._table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        attempt = registration._row(cur.fetchone())
        if not attempt:
            raise LookupError("注册 Attempt 不存在")
        registration._require_current_execution(cur, attempt, run_id=run_id, execution_id=execution_id, email=email)
        pool = (record_store.get_row_by(record_store.OUTLOOK_POOL, "email", email, conn=conn, lower=True, for_update=True)
                if confirmed else None)
        record_store.advisory_xact_lock(conn, f"registered-account:{email.lower()}")
        account = record_store.get_row_by(record_store.ACCOUNTS, "email", email, conn=conn, lower=True, for_update=True)
        if not account or int(account["id"]) != int(attempt.get("account_id") or 0):
            raise ValueError("2FA 检查点原账号不匹配")
        extra = dict(registration._decode(account.get("extra_json")) or {})
        changes = {}
        if confirmed:
            pending = str(extra.get("totp_pending_secret") or "")
            if pending and pending != secret:
                raise ValueError("2FA 确认密钥与待确认密钥不匹配")
            extra.pop("totp_pending_secret", None)
            extra.pop("totp_setup_pending", None)
            extra["twofa"] = {"status": "success", "message": "协议 2FA 已启用"}
            changes["totp_secret"] = secret
        else:
            extra["totp_pending_secret"] = secret
            extra["totp_setup_pending"] = True
            extra["twofa"] = {"status": "pending", "message": "2FA 密钥已保存，激活结果待确认"}
        changes["extra_json"] = json.dumps(extra, ensure_ascii=False)
        record_store.patch_row(record_store.ACCOUNTS, int(account["id"]), changes, conn=conn)
        if confirmed:
            if pool:
                record_store.patch_row(record_store.OUTLOOK_POOL, int(pool["id"]), {"totp_secret": secret}, conn=conn)
