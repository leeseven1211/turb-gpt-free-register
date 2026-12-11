"""注册请求提交的持久化证据。"""

from __future__ import annotations

import json
import hashlib
import uuid

from core.storage import registration


def record_submission_fact(
    attempt_id: int,
    *,
    submission_id: str,
    kind: str,
    stage: str,
    phase: str,
    run_id: int | None = None,
    execution_id: str | None = None,
    job_id: int | None = None,
    endpoint_kind: str = "unknown",
    http_method: str = "",
    http_status: int | None = None,
    result: str = "",
    error_type: str = "",
    duration_ms: int | None = None,
    replacement_submission_id: str = "",
) -> dict:
    """追加浏览器提交事实并建立当前 Run 的 dispatch 围栏。

    该接口只接受白名单元数据。``private_context`` 是已有的私有恢复列，因而
    不新增主存储 schema；公开事件仅携带同一白名单，绝不写入请求体、Token、
    Cookie、密码或 OTP。旧 Run 的未决事实保留作审计，但不阻止新的重试 Run 派发。
    """
    from core.auth.browser.browser_submission import _PHASE_PRIORITY, fact_from_mapping, unresolved_submission_ids

    fact = fact_from_mapping({
        "submission_id": submission_id, "kind": kind, "stage": stage, "phase": phase,
        "endpoint_kind": endpoint_kind, "http_method": http_method, "http_status": http_status,
        "result": result, "error_type": error_type, "duration_ms": duration_ms,
        "replacement_submission_id": replacement_submission_id,
    })
    if fact["phase"] == "superseded" and fact["error_type"] == "saved_password_relogin":
        raise ValueError("已保存密码重登录替代必须使用专用校验入口")
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {registration._table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        raw = cur.fetchone()
        attempt = registration._row(raw)
        if attempt is None:
            raise LookupError("注册 Attempt 不存在")
        email = str(attempt.get("email_snapshot") or attempt.get("email") or "").strip()
        registration._require_current_execution(cur, attempt, run_id=run_id, execution_id=execution_id, email=email)
        private = dict(registration._decode(raw.get("private_context")) or {})
        facts = private.get("submission_facts")
        facts = list(facts) if isinstance(facts, list) else []
        route_authorization = private.get("route_resume_authorization") or {}
        password = private.get("password")
        if (
            route_authorization.get("mode") == "preauth"
            and route_authorization.get("run_id") == run_id
            and route_authorization.get("execution_id") == execution_id
            and not route_authorization.get("candidate_digest")
            and isinstance(password, str) and password
            and registration._route_preauth_email_confirmed(route_authorization, facts, run_id=run_id)
        ):
            # 原来无候选的认证链确认后可首次生成候选；在本次事务绑定摘要，
            # 后续派发仍核对同一候选，不能把有候选时的摘要保护变成通配许可。
            route_authorization = {**route_authorization,
                                   "candidate_digest": hashlib.sha256(password.encode()).hexdigest()}
            private["route_resume_authorization"] = route_authorization
        key = (fact["submission_id"], fact["phase"])
        # 每个 Run 内的未决动作仍阻止本 Run 重复派发；旧 Run 的未知结果保留记录，
        # 但显式重试会创建新 Run，因此不作为新 Run 的派发门槛。
        if fact["phase"] == "dispatch_intent":
            unresolved = unresolved_submission_ids(facts)
            unresolved_items = [
                item for item in facts
                if isinstance(item, dict)
                and item.get("submission_id") in unresolved
                and item.get("submission_id") != fact["submission_id"]
                and (
                    (run_id is None and item.get("run_id") is None)
                    or (
                        run_id is not None
                        and str(item.get("run_id") or "") == str(int(run_id))
                    )
                )
            ]
            explicit_resume_run = False
            if run_id is not None:
                cur.execute(
                    f"SELECT attempt_id, status, action_type, execution_id FROM {registration._table('registration_runs')} WHERE id=%s",
                    (int(run_id),),
                )
                run_row = registration._row(cur.fetchone()) or {}
                explicit_resume_run = bool(
                    run_row.get("attempt_id") == int(attempt_id)
                    and str(run_row.get("action_type") or "") == "registration_resume"
                    and str(run_row.get("status") or "") in {"queued", "running"}
                    and (execution_id is None or str(run_row.get("execution_id") or "") == str(execution_id))
                )
            route_resume = registration._route_resume_authorized(private, run_id=run_id, execution_id=execution_id)
            preauth_authorized = registration._route_preauth_authorized(private, run_id=run_id, execution_id=execution_id)
            route_preauth = private.get("route_resume_authorization") or {}
            same_route_authorization = (
                route_preauth.get("run_id") == run_id
                and route_preauth.get("execution_id") == execution_id
            )
            prior_ids = set(route_preauth.get("prior_submission_ids") or []) if same_route_authorization else set()
            # 新认证链确认之后只豁免已绑定的旧前置请求；旧 unknown 仍留在历史。
            preauth_continued = (
                preauth_authorized
                and registration._route_preauth_email_confirmed(route_preauth, facts, run_id=run_id)
            )
            if preauth_continued:
                unresolved_items = [item for item in unresolved_items if item.get("submission_id") not in prior_ids]
            preauth_allowed = bool(
                preauth_authorized
                and fact["kind"] == "email" and fact["stage"] in {"nextauth", "submit_email"}
                and fact["endpoint_kind"] in {"email_submit", "nextauth_csrf", "nextauth_signin"}
                and all(item.get("kind") == "email" and item.get("stage") in {"nextauth", "submit_email"}
                        and item.get("submission_id") in prior_ids for item in unresolved_items)
            )
            resume_login = (
                fact["kind"] == "resume_login"
                and (explicit_resume_run or route_resume)
                and fact["stage"] in {
                    "submit_email", "nextauth", "login_password", "password_create", "email_otp", "otp_resend",
                }
                and (explicit_resume_run or fact["stage"] != "password_create")
                and (explicit_resume_run or all(item.get("submission_id") in prior_ids for item in unresolved_items))
                and bool((attempt.get("data") or {}).get("has_password"))
                and bool(private.get("password"))
                and str(attempt.get("checkpoint") or "") in {
                    "password_request_started", "password_confirmed", "otp_started",
                    "otp_confirmed", "account_request_started", "account_confirmed",
                    "token_obtained", "postprocessing", "manual_reconcile", "failed",
                }
            )
            profile_completion = route_resume and registration._route_first_profile_allowed(
                fact, facts, unresolved_items, route_preauth, run_id=run_id,
            )
            # 只有 registration_resume Run 可以用 resume_login 标记登录请求。
            # 普通注册重跑使用自己的初始注册流程，不能伪装成登录续跑。
            if fact["kind"] == "resume_login" and not (explicit_resume_run or route_resume):
                raise ValueError("resume_login 提交必须使用显式 registration_resume Run")
            # 同一 Run 中 OTP 重发结果未知时，不允许再次点击重发。
            if resume_login and fact["stage"] == "otp_resend" and any(
                str(item.get("stage") or "") == "otp_resend" for item in unresolved_items
            ):
                resume_login = False
            if unresolved_items and not (resume_login or preauth_allowed or profile_completion):
                raise ValueError("当前 Run 仍有未决浏览器提交，拒绝重复派发请求")
        if not any((item.get("submission_id"), item.get("phase")) == key for item in facts if isinstance(item, dict)):
            stored_fact = dict(fact)
            if run_id is not None:
                stored_fact["run_id"] = int(run_id)
            facts.append(stored_fact)
        route_authorization = private.get("route_resume_authorization") or {}
        if (fact["phase"] == "confirmed" and fact["kind"] == "email"
                and fact["stage"] == "submit_email" and fact["result"] == "success"
                and route_authorization.get("mode") == "preauth"
                and route_authorization.get("run_id") == run_id
                and route_authorization.get("execution_id") == execution_id
                and fact["submission_id"] not in set(route_authorization.get("prior_submission_ids") or [])
                and any(item.get("submission_id") == fact["submission_id"]
                        and item.get("phase") == "dispatch_intent" for item in facts)):
            route_authorization["confirmed_email_submission_id"] = fact["submission_id"]
            private["route_resume_authorization"] = route_authorization
        # 只保留最近事实，避免一个 Attempt 的浏览器恢复历史无限增长；每个仍未收口的
        # submission 继续保留最高阶段，方便后续核对其跨 Run 的完整历史。
        recent_facts = facts[-128:]
        unresolved = unresolved_submission_ids(facts)
        required: dict[tuple[str, str], dict] = {}
        for index, item in enumerate(facts):
            if not isinstance(item, dict) or item.get("submission_id") not in unresolved:
                continue
            item_key = (str(item.get("submission_id") or ""), str(item.get("phase") or ""))
            rank = (_PHASE_PRIORITY.get(item_key[1], 0), index)
            previous = required.get((item_key[0], ""))
            previous_rank = previous.get("_rank", (-1, -1)) if previous else (-1, -1)
            if rank >= previous_rank:
                required[(item_key[0], "")] = {"_fact": item, "_rank": rank}
        preserved = [entry["_fact"] for entry in required.values()]
        preserved_keys = {(item.get("submission_id"), item.get("phase")) for item in preserved}
        private["submission_facts"] = preserved + [
            item for item in recent_facts
            if isinstance(item, dict) and (item.get("submission_id"), item.get("phase")) not in preserved_keys
        ]
        data = dict(attempt.get("data") or {})
        # CDP response/request 事件可能晚于页面 confirmed 抵达；同一提交只能
        # 向更高阶段推进，不能让 UI 投影回退到 request_observed。
        same_submission = [
            item for item in facts
            if isinstance(item, dict) and item.get("submission_id") == fact["submission_id"]
        ]
        effective = max(
            same_submission,
            key=lambda item: _PHASE_PRIORITY.get(str(item.get("phase") or ""), 0),
            default=fact,
        )
        data["last_submission_phase"] = effective["phase"]
        data["last_submission_kind"] = effective["kind"]
        cur.execute(
            f"UPDATE {registration._table('registration_attempts')} SET private_context=%s::jsonb, data=%s::jsonb, updated_at=%s WHERE id=%s",
            (json.dumps(private, ensure_ascii=False), json.dumps(data, ensure_ascii=False), registration._now(), int(attempt_id)),
        )
        registration._insert_event(
            cur, attempt_id=int(attempt_id), run_id=run_id, job_id=job_id,
            checkpoint=str(attempt.get("checkpoint") or "created"), event_type="auth_submission_fact",
            level="INFO" if fact["phase"] not in {"unknown", "rejected"} else "WARNING",
            message=f"浏览器认证提交事实：{fact['kind']} {fact['phase']}", detail=fact,
            execution_id=execution_id, event_uuid=str(uuid.uuid5(
                uuid.NAMESPACE_URL, f"turb-auth-submission:{attempt_id}:{fact['submission_id']}:{fact['phase']}"
            )),
        )
        return fact
