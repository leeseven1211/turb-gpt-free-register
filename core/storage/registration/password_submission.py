"""以候选密码重新登录的提交证据取代旧的待确认记录。"""

from __future__ import annotations

import json
import uuid

from core.storage import registration


def supersede_saved_password_login_submission(
    attempt_id: int, *, submission_id: str, replacement_submission_id: str,
    email: str, password: str, run_id: int, execution_id: str, job_id: int | None = None,
) -> dict:
    """已确认的同身份重登录替代受控刷新前的未知登录，保留原始未知历史。"""
    if not submission_id or not replacement_submission_id or submission_id == replacement_submission_id:
        raise ValueError("已保存密码重登录必须关联两个不同提交")
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {registration._table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        attempt = cur.fetchone()
        if attempt is None:
            raise LookupError("注册 Attempt 不存在")
        return registration._complete_saved_password_login_submission(
            cur, attempt=attempt, submission_id=submission_id, replacement_submission_id=replacement_submission_id,
            email=email, password=password, run_id=run_id, execution_id=execution_id, job_id=job_id,
        )



def _complete_saved_password_login_submission(
    cur, *, attempt: dict, submission_id: str | None, replacement_submission_id: str,
    email: str, password: str, run_id: int, execution_id: str, job_id: int | None,
    require_network: bool = False,
) -> dict:
    """复用调用者持有的 Attempt 锁与事务；候选换密不能另开收口事务。"""
    from core.auth.browser.browser_submission import _PHASE_PRIORITY, fact_from_mapping

    if not replacement_submission_id or submission_id == replacement_submission_id:
        raise ValueError("已保存密码重登录必须关联两个不同提交")
    registration._require_current_execution(cur, attempt, run_id=run_id, execution_id=execution_id, email=email)
    cur.execute(f"SELECT action_type, job_id FROM {registration._table('registration_runs')} WHERE id=%s", (int(run_id),))
    run = registration._row(cur.fetchone()) or {}
    private = dict(registration._decode(attempt.get("private_context")) or {})
    if (run.get("action_type") != "registration_resume"
            and not registration._route_resume_authorized(private, run_id=run_id, execution_id=execution_id)) or run.get("job_id") != job_id:
        raise ValueError("已保存密码重登录必须使用原任务的显式续跑")
    if not password or private.get("password") != password:
        raise ValueError("已保存密码重登录的原密码不匹配")
    facts = list(private.get("submission_facts") or [])
    pair = []
    for identifier in (submission_id, replacement_submission_id) if submission_id else (replacement_submission_id,):
        history = [item for item in facts if isinstance(item, dict) and item.get("submission_id") == identifier]
        if not history or not all(
            item.get("kind") == "resume_login" and item.get("stage") == "login_password"
            and item.get("endpoint_kind") == "password_submit" and item.get("http_method") == "POST"
            and item.get("run_id") == int(run_id) for item in history
        ) or not any(item.get("phase") == "dispatch_intent" for item in history):
            raise ValueError("已保存密码重登录的同 Run 原提交不匹配")
        pair.append(max(history, key=lambda item: _PHASE_PRIORITY.get(item.get("phase"), 0)))
        if require_network and identifier == replacement_submission_id:
            responses = [item for item in history if item.get("phase") == "response_observed"]
            # DOM confirmed 可能先于 CDP 响应落库，不能只读取最高阶段的 HTTP 状态。
            if (not any(item.get("phase") == "request_observed" for item in history)
                    or not responses or not all(type(item.get("http_status")) is int
                                               and 200 <= item["http_status"] < 300 for item in responses)
                    or any(type(item.get("http_status")) is int and not 200 <= item["http_status"] < 300
                           for item in history)):
                raise ValueError("候选登录缺少同提交成功网络事实")
    new = pair[-1]
    if new.get("phase") != "confirmed" or new.get("result") != "success":
        raise ValueError("替代登录尚未确认成功")
    if not submission_id:
        return new
    old = pair[0]
    # 已绑定的迟到响应可以先于本事务收口旧动作，保留该真实终态即可。
    if old.get("phase") in {"confirmed", "rejected", "not_dispatched"}:
        return old
    if old.get("phase") == "superseded":
        if (old.get("replacement_submission_id") == replacement_submission_id
                and old.get("error_type") == "saved_password_relogin" and old.get("result") == "unknown"):
            return old
        raise ValueError("原登录已被其他提交替代")
    if old.get("phase") != "unknown":
        raise ValueError("原登录并非未知提交")
    fact = fact_from_mapping({**old, "phase": "superseded", "result": "unknown",
                              "error_type": "saved_password_relogin",
                              "replacement_submission_id": replacement_submission_id})
    private["submission_facts"] = [*facts, {**fact, "run_id": int(run_id)}]
    attempt_id = int(attempt["id"])
    cur.execute(f"UPDATE {registration._table('registration_attempts')} SET private_context=%s::jsonb, updated_at=%s WHERE id=%s",
                (json.dumps(private, ensure_ascii=False), registration._now(), attempt_id))
    registration._insert_event(cur, attempt_id=attempt_id, run_id=run_id, job_id=job_id,
                  checkpoint=str(attempt.get("checkpoint") or "created"), event_type="auth_submission_fact",
                  level="INFO", message="已保存密码重登录已确认，原未知登录由新提交替代", detail=fact,
                  execution_id=execution_id, event_uuid=str(uuid.uuid5(
                      uuid.NAMESPACE_URL, f"turb-auth-submission:{attempt_id}:{submission_id}:superseded")))
    # 候选确认随后还要更新同一 Attempt 的密码，复用快照时保留刚追加的收口事实。
    attempt["private_context"] = private
    return fact
