"""账号记录的读模型和兼容导出。"""
from __future__ import annotations

import json
from datetime import datetime

from core.storage.accounts.credential_state import token_state

from core.storage._common import (
    _PLAN_CHECK_QUEUE_STALE_SECONDS,
    _PLAN_CHECK_STALE_SECONDS,
)


def account_password(row: dict) -> str:
    """读取 OpenAI 账号密码，不把邮箱池 password 当成账号密码。"""
    raw_extra = row.get("extra_json") or {}
    if isinstance(raw_extra, str):
        try:
            raw_extra = json.loads(raw_extra)
        except (TypeError, ValueError, json.JSONDecodeError):
            raw_extra = {}
    if isinstance(raw_extra, dict):
        password = (
            raw_extra.get("account_password")
            or raw_extra.get("login_password")
            or raw_extra.get("registration_password")
            or ""
        )
        if password:
            return str(password).strip()
    return str(
        row.get("account_password")
        or row.get("login_password")
        or row.get("registration_password")
        or ""
    ).strip()


_account_password = account_password


def account_line(row: dict) -> str:
    """生成账号整行：邮箱素材、Token、OpenAI 密码和 TOTP 密钥。"""
    base = row.get("original_email_line") or row.get("email") or ""
    token = row.get("access_token") or ""
    password = _account_password(row)
    totp = row.get("totp_secret") or ""
    parts = [base, token]
    if password or totp:
        parts.append(password)
    if totp:
        parts.append(totp)
    return "----".join(parts)


_account_line = account_line


def _decorate_account(row: dict) -> dict:
    out = dict(row)
    out["token_state"] = token_state(row)
    # 完整 ChatGPT session 只供存储层/恢复流程使用，不随普通账号读模型返回。
    out.pop("chatgpt_session", None)
    # New mailbox credentials are retained for worker-side recovery only; they
    # must never ride along with ordinary account reads or compact responses.
    out.pop("email_change_material_line", None)
    out["note"] = out.get("note") or ""
    out["note_updated_at"] = out.get("note_updated_at") or ""
    plan_status = out.get("plan_check_status")
    if plan_status in {"queued", "running"}:
        try:
            stamp_key = "plan_check_queued_at" if plan_status == "queued" else "plan_check_started_at"
            stale_after = _PLAN_CHECK_QUEUE_STALE_SECONDS if plan_status == "queued" else _PLAN_CHECK_STALE_SECONDS
            started_at = datetime.fromisoformat(str(out.get(stamp_key) or ""))
            deadline_text = out.get("plan_check_deadline_at") if plan_status == "running" else None
            try:
                deadline = datetime.fromisoformat(str(deadline_text)) if deadline_text else None
                within_budget = bool(deadline and deadline > datetime.now(deadline.tzinfo))
            except (TypeError, ValueError):
                within_budget = False
            if not within_budget and (datetime.now(started_at.tzinfo) - started_at).total_seconds() >= stale_after:
                out["plan_check_status"] = "failed"
                out["plan_check_error"] = "上次套餐查询状态已超时，可重新查询"
                out["plan_check_stale"] = True
        except (TypeError, ValueError):
            out["plan_check_status"] = "failed"
            out["plan_check_error"] = "上次套餐查询状态异常，可重新查询"
            out["plan_check_stale"] = True
    out["copy_line"] = _account_line(out)
    return out


def decorate_account(row: dict) -> dict:
    """管理读模型使用的稳定账号装饰入口。"""
    return _decorate_account(row)


def _account_matches_plan_filter(row: dict, plan_filter: str | None = None) -> bool:
    """账号套餐过滤。plus 表示已开通 Plus（兼容 plus/chatgpt_plus/plus_trial 等标记）。"""
    f = str(plan_filter or "").strip().lower()
    if not f or f in {"all", "any"}:
        return True
    plan = (str(row.get("current_plan_type") or "").strip() or str(row.get("plan_type") or "").strip()).lower()
    if f == "plus":
        # “free(可Plus试用)”/plus_trial_eligible 只是可试用，不算已开通 Plus。
        # 只有套餐字段本身是 Plus/ChatGPT Plus/plus_* 且不含 free 时才命中。
        return "plus" in plan and "free" not in plan
    if f == "free":
        return plan == "free"
    return plan == f
