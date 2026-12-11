"""网络路由恢复允许的注册提交与继续条件。"""

from __future__ import annotations

import json
import hashlib

from core.storage import registration


def _route_resume_authorized(private: dict, *, run_id: int | None, execution_id: str | None) -> bool:
    authorization = private.get("route_resume_authorization")
    password = private.get("password")
    return bool(
        isinstance(authorization, dict) and run_id is not None and execution_id
        and authorization.get("run_id") == int(run_id)
        and authorization.get("execution_id") == str(execution_id)
        and authorization.get("mode") == "identity_login"
        and isinstance(password, str) and password
        and authorization.get("candidate_digest") == hashlib.sha256(password.encode()).hexdigest()
    )



def _route_preauth_authorized(private: dict, *, run_id: int | None, execution_id: str | None) -> bool:
    authorization = private.get("route_resume_authorization")
    password = private.get("password")
    digest = hashlib.sha256(password.encode()).hexdigest() if isinstance(password, str) and password else ""
    return bool(
        isinstance(authorization, dict) and run_id is not None and execution_id
        and authorization.get("run_id") == int(run_id)
        and authorization.get("execution_id") == str(execution_id)
        and authorization.get("mode") == "preauth"
        and authorization.get("candidate_digest", "") == digest
    )



def _route_preauth_email_confirmed(authorization: dict, facts: list, *, run_id: int | None) -> bool:
    return any(
        isinstance(item, dict)
        and item.get("submission_id") == authorization.get("confirmed_email_submission_id")
        and item.get("phase") == "confirmed" and item.get("result") == "success"
        and item.get("kind") == "email" and item.get("stage") == "submit_email"
        and item.get("run_id") == run_id
        for item in facts
    )



def _route_first_profile_allowed(fact: dict, facts: list, unresolved_items: list,
                                 authorization: dict, *, run_id: int | None) -> bool:
    """新认证已成功且资料从未派发时补资料，不把旧密码/验码未知倒写成功。"""
    from core.auth.browser.browser_submission import _PHASE_PRIORITY

    if not (fact["kind"] == "profile" and fact["stage"] == "profile"
            and fact["endpoint_kind"] == "profile_submit" and fact["http_method"] == "POST"):
        return False
    prior = set(authorization.get("prior_submission_ids") or [])
    if any(item.get("submission_id") not in prior for item in unresolved_items):
        return False
    history: dict[str, list] = {}
    for item in facts:
        if isinstance(item, dict):
            history.setdefault(str(item.get("submission_id") or ""), []).append(item)
    for items in history.values():
        latest = max(items, key=lambda item: _PHASE_PRIORITY.get(item.get("phase"), 0))
        if latest.get("kind") == "profile" and latest.get("phase") not in {"prepared", "not_dispatched", "rejected"}:
            return False
    for items in history.values():
        latest = max(items, key=lambda item: _PHASE_PRIORITY.get(item.get("phase"), 0))
        if not (
            latest.get("run_id") == run_id and latest.get("kind") == "resume_login"
            and latest.get("stage") in {"login_password", "email_otp"}
            and latest.get("phase") == "confirmed" and latest.get("result") == "success"
        ):
            continue
        if (any(item.get("phase") == "request_observed" for item in items)
                and any(item.get("phase") == "response_observed"
                        and type(item.get("http_status")) is int and 200 <= item["http_status"] < 300
                        for item in items)
                and not any(type(item.get("http_status")) is int and item["http_status"] >= 300 for item in items)):
            return True
    return False



def authorize_route_resume(
    attempt_id: int, *, email: str, run_id: int, execution_id: str,
    previous_route_no: int, route_attempt_no: int,
) -> bool:
    """新线路只授权当前执行用原候选登录；旧提交事实不被替换或追认。"""
    if (type(previous_route_no) is not int or type(route_attempt_no) is not int
            or previous_route_no < 1 or route_attempt_no != previous_route_no + 1):
        raise ValueError("恢复授权必须绑定紧接原线路的新线路")
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {registration._table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        raw = cur.fetchone()
        attempt = registration._row(raw)
        if attempt is None:
            raise LookupError("注册 Attempt 不存在")
        registration._require_current_execution(cur, attempt, run_id=run_id, execution_id=execution_id, email=email)
        cur.execute(f"SELECT action_type, status FROM {registration._table('registration_runs')} WHERE id=%s", (int(run_id),))
        run = registration._row(cur.fetchone()) or {}
        if run.get("action_type") not in {"registration", "registration_resume"} or run.get("status") != "running":
            raise ValueError("换线恢复只允许当前运行的注册执行")
        private = dict(registration._decode(raw.get("private_context")) or {})
        password = private.get("password")
        has_candidate = isinstance(password, str) and bool(password)
        from core.auth.browser.browser_submission import _PHASE_PRIORITY, unresolved_submission_ids
        submission_facts = private.get("submission_facts") or []
        unresolved = unresolved_submission_ids(submission_facts)
        effective: dict[str, dict] = {}
        for item in submission_facts:
            if not isinstance(item, dict):
                continue
            identifier = str(item.get("submission_id") or "")
            prior_fact = effective.get(identifier, {})
            if _PHASE_PRIORITY.get(item.get("phase"), 0) >= _PHASE_PRIORITY.get(prior_fact.get("phase"), -1):
                effective[identifier] = item
        # prepared 只证明本地候选已保存；必须同时确认从未派发身份写入，
        # 避免仅凭密码字段把前置换线当作原账号登录，或把旧未知写入降级。
        prepared_preauth = bool(
            has_candidate and private.get("password_state") == "prepared"
            and attempt.get("checkpoint") in {"created", "email_claimed", "auth_started", "failed"}
            and not attempt.get("account_id")
            and not any(
                (item.get("kind") in {"password", "otp", "profile"} or item.get("endpoint_kind") in {
                    "password_submit", "profile_submit", "otp_submit", "otp_resend",
                }) and item.get("phase") not in {"prepared", "not_dispatched"}
                for item in effective.values()
            )
        )
        unresolved_items = [
            item for item in private.get("submission_facts") or []
            if item.get("submission_id") in unresolved
            and str(item.get("run_id") or "") == str(int(run_id))
        ]
        if not has_candidate and (
            not unresolved_items or any(item.get("kind") != "email" or item.get("stage") not in {
                "nextauth", "submit_email",
            } for item in unresolved_items)
        ):
            return False
        prior = private.get("route_resume_authorization") or {}
        if (prior.get("run_id") == int(run_id)
                and int(prior.get("route_attempt_no") or 0) > route_attempt_no):
            raise ValueError("旧线路不能覆盖新的恢复授权")
        private["route_resume_authorization"] = {
            "run_id": int(run_id), "execution_id": str(execution_id),
            "previous_route_no": previous_route_no, "route_attempt_no": route_attempt_no,
            "mode": "identity_login" if has_candidate and not prepared_preauth else "preauth",
            "candidate_digest": hashlib.sha256(password.encode()).hexdigest() if has_candidate else "",
            "prior_submission_ids": sorted(unresolved),
        }
        cur.execute(f"UPDATE {registration._table('registration_attempts')} SET private_context=%s::jsonb, updated_at=%s WHERE id=%s",
                    (json.dumps(private, ensure_ascii=False), registration._now(), int(attempt_id)))
        registration._insert_event(
            cur, attempt_id=int(attempt_id), run_id=int(run_id), job_id=attempt.get("job_id"),
            checkpoint=str(attempt.get("checkpoint") or "created"), event_type="route_resume_authorized",
            level="INFO", message="新线路已授权原身份登录，保留原始未决提交",
            detail={"previous_route_no": previous_route_no, "route_attempt_no": route_attempt_no},
            execution_id=execution_id, event_uuid=None,
        )
        return True
