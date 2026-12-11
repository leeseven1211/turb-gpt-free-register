"""账号配置步骤的持久化读回和远端回执分类。"""
from __future__ import annotations

import json
import re
from collections.abc import Mapping
from typing import Any

from core import db
from core.storage.accounts import protocol_sessions


_SAFE_REPLAY_EVIDENCE_KEYS = frozenset({
    "available", "capture_kind", "compared_fields", "coverage", "driver",
    "matched", "mismatched_fields", "missing_fields", "reason", "snapshot_id",
    "status", "strict", "compatible", "registration_snapshot_present",
    "source_kernel_bound", "full_tls_equivalence_verified",
    "source_vm_observed", "source_vm_unobserved",
    "source_http_explicit_headers_observed",
    "source_vm_match_verified", "source_http_match_verified",
})


def _safe_replay_evidence(value: Any, depth: int = 0) -> Any:
    """只保留重放比对结论，过滤 raw、candidate 和凭据内容。"""
    if depth > 4:
        return "[truncated]"
    if isinstance(value, Mapping):
        result = {}
        for key, item in list(value.items())[:80]:
            name = str(key).lower()
            if name not in _SAFE_REPLAY_EVIDENCE_KEYS:
                continue
            if name == "source_vm_unobserved":
                paths = item if isinstance(item, (list, tuple)) else ()
                result[name] = [
                    path[:300] for path in list(paths)[:80]
                    if isinstance(path, str) and re.fullmatch(r"[A-Za-z0-9_.\[\]-]{1,300}", path)
                ]
            else:
                result[name] = _safe_replay_evidence(item, depth + 1)
        return result
    if isinstance(value, (list, tuple)):
        return [_safe_replay_evidence(item, depth + 1) for item in list(value)[:80]]
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return value[:300]
    return None


def _replay_result_fields(result: Mapping[str, Any]) -> dict[str, Any]:
    fields = {}
    for key in ("replay_mode", "replay_status", "replay_driver", "replay_snapshot_id"):
        if result.get(key) is not None:
            fields[key] = result[key]
    evidence = _safe_replay_evidence(result.get("replay_evidence"))
    if evidence:
        fields["replay_evidence"] = evidence
    return fields


def _setup_step_result(result: Mapping[str, Any], step: str) -> Mapping[str, Any]:
    """从不同版本的账号配置组合结果中取出单步回执。"""
    step_results = result.get("step_results")
    if isinstance(step_results, Mapping):
        value = step_results.get(step)
        if isinstance(value, Mapping):
            return value
    setup_results = result.get("setup_step_results")
    if isinstance(setup_results, (list, tuple)):
        for item in setup_results:
            if not isinstance(item, Mapping) or str(item.get("step") or "") != step:
                continue
            value = item.get("result")
            if isinstance(value, Mapping):
                return value
    alias = {"password": "password_setup", "twofa": "twofa_setup", "plan_check": "plan_check"}.get(step)
    value = result.get(alias) if alias else None
    if isinstance(value, Mapping):
        return value
    return result if step == "password" else {}


def _password_reset_outcome(result: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """识别 P1 改密回执，兼容直接结果和 step_results 包装。"""
    candidates = []
    for value in (
        _setup_step_result(result, "password"),
        result.get("password_setup"),
        result,
    ):
        if isinstance(value, Mapping) and value not in candidates:
            candidates.append(value)
    for value in candidates:
        if (
            str(value.get("password_reset") or "").strip().lower() == "confirmed"
            and value.get("password_confirmed") is True
        ):
            return value
    return None


def account_setup_readback(
    account_id: int,
    email: str,
    steps: set[str],
    result: Mapping[str, Any],
) -> tuple[bool, dict[str, bool]]:
    """Verify local business persistence before publishing remote confirmed."""
    account = db.get_account(int(account_id)) or db.get_account_by_email(email) or {}
    raw_extra = account.get("extra_json") or {}
    if isinstance(raw_extra, str):
        try:
            raw_extra = json.loads(raw_extra)
        except (TypeError, ValueError, json.JSONDecodeError):
            raw_extra = {}
    extra = raw_extra if isinstance(raw_extra, Mapping) else {}
    checks: dict[str, bool] = {}
    if "password" in steps:
        from core.accounts.password_evidence import password_is_confirmed

        checks["password"] = password_is_confirmed(account)
        password_result = _password_reset_outcome(result)
        if password_result is not None:
            token = str(account.get("access_token") or "").strip()
            checks["access_token"] = bool(token)
            try:
                session = db.get_account_chatgpt_session(int(account_id))
            except Exception:
                session = None
            checks["session"] = bool(
                isinstance(session, Mapping)
                and str(session.get("accessToken") or "").strip() == token
            )
            try:
                private_session = protocol_sessions.load_session(int(account_id), email)
            except Exception:
                private_session = None
            checks["protocol_session"] = bool(
                isinstance(private_session, Mapping)
                and isinstance(private_session.get("cookies"), list)
                and bool(private_session.get("cookies"))
            )
            if (
                str(password_result.get("status") or "").strip().lower()
                in {"success", "completed"}
                and password_result.get("completion_pending") is not True
            ):
                checks["credentials_saved"] = password_result.get("credentials_saved") is True
                checks["business_verified"] = password_result.get("business_verified") is True
    if "twofa" in steps:
        checks["twofa"] = bool(str(account.get("totp_secret") or "").strip()) and not bool(
            extra.get("totp_setup_pending")
        )
    if "plan_check" in steps:
        checks["plan_check"] = str(account.get("plan_check_status") or "").strip().lower() == "success"
    status = str(result.get("status") or "").strip().lower()
    if status == "deactivated":
        checks["account_status"] = str(account.get("account_status") or "").strip().lower() == "deactivated"
    return bool(checks) and all(checks.values()), checks


def account_setup_receipt(
    account_id: int,
    email: str,
    steps: set[str],
    result: Mapping[str, Any],
    *,
    task_type: str | None = None,
) -> tuple[str, dict[str, Any]]:
    """Map an adapter result to the common remote receipt safety states."""
    status = str(result.get("status") or "").strip().lower()
    detail: dict[str, Any] = {
        "remote_response_received": True,
        "remote_result_confirmed": status in {"success", "completed", "deactivated"}
        or bool(result.get("ok")),
    }
    if (
        result.get("password_driver") == "protocol"
        or isinstance(result.get("step_results"), Mapping)
        or _password_reset_outcome(result) is not None
    ):
        completed = set()
        rejected = False
        evidence = []
        for step in sorted(steps):
            value = _setup_step_result(result, step)
            outcome = value if isinstance(value, Mapping) else {}
            receipt_state = outcome.get("remote_receipt_state")
            if step == "plan_check":
                receipt_state = "confirmed" if outcome.get("ok") else "not_submitted"
            elif step == "password" and _password_reset_outcome(result) is not None:
                # P1 的 confirmed 表示远端密码已经确认；收尾失败只影响
                # 本地凭据/业务核验，不得倒退为改密远端未知。
                receipt_state = "confirmed"
            elif receipt_state in {None, "none", "not_submitted"} and outcome.get("mutation_submitted") is False:
                receipt_state = "not_submitted"
            elif receipt_state is None and outcome.get("ok"):
                receipt_state = "confirmed"
            evidence.append({"step": step, "ok": bool(outcome.get("ok")), "receipt_state": receipt_state or "unknown"})
            detail["setup_step_receipts"] = evidence
            if receipt_state == "rejected":
                rejected = True
            elif receipt_state == "not_submitted":
                continue
            elif receipt_state == "confirmed" and (
                outcome.get("ok") or (step == "password" and _password_reset_outcome(result) is not None)
            ):
                completed.add(step)
            else:
                return "unknown", detail
        if not completed:
            if rejected:
                return "rejected", detail
            return "not_submitted", {**detail, "mutation_submitted": False, "action_dispatched": False}
        password_result = _password_reset_outcome(result)
        if (
            password_result is not None
            and task_type in {"password_change", "password_reset_required"}
            and steps == {"password"}
            and password_result.get("completed_recheck") is True
            and password_result.get("completion_pending") is False
            and password_result.get("mutation_submitted") is False
            and password_result.get("action_dispatched") is False
        ):
            # 已完成改密后的只读复验没有在本 Run 发起新的远端 mutation。
            # 保留既有密码确认事实，但不伪造本地写回或读回确认。
            for key in (
                "password_reset", "password_confirmed", "credentials_saved",
                "business_verified", "completion_pending", "completed_recheck",
                "stage", "cause_code", "retryable",
            ):
                if key in password_result and password_result.get(key) is not None:
                    detail[key] = password_result[key]
            detail.update({
                "remote_result_confirmed": True,
                "remote_password_confirmed": True,
                "mutation_submitted": False,
                "action_dispatched": False,
            })
            detail.update(_replay_result_fields(password_result))
            return "not_submitted", detail
        local_confirmed, checks = account_setup_readback(account_id, email, completed, result)
        detail.update({
            "remote_result_confirmed": True,
            "local_business_writeback_confirmed": local_confirmed,
            "local_readback_confirmed": local_confirmed,
            "local_readback_checks": checks,
        })
        if password_result is not None:
            detail.update(_replay_result_fields(password_result))
            for key in (
                "password_reset", "password_confirmed", "credentials_saved",
                "business_verified", "completion_pending", "completed_recheck",
                "stage", "cause_code", "retryable",
            ):
                if key in password_result and password_result.get(key) is not None:
                    detail[key] = password_result.get(key)
            if password_result.get("completion_pending") is True:
                detail["remote_password_confirmed"] = True
                return ("confirmed" if local_confirmed else "local_commit_required"), detail
        return ("confirmed" if local_confirmed else "local_commit_required"), detail
    if status == "unsupported":
        return "rejected", detail
    if status not in {"success", "completed", "deactivated"} and not result.get("ok"):
        return "unknown", detail
    local_confirmed, checks = account_setup_readback(
        account_id, email, steps, result,
    )
    detail.update({
        "local_business_writeback_confirmed": local_confirmed,
        "local_readback_confirmed": local_confirmed,
        "local_readback_checks": checks,
    })
    return ("confirmed" if local_confirmed else "local_commit_required"), detail
