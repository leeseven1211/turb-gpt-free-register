# -*- coding: utf-8 -*-
"""已注册账号的 CRUD、凭据字段、读模型列表、套餐回写与代理补齐仓储。"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Mapping

from core.accounts.plans.promotion import DISCOUNT, ELIGIBLE_PROMO_KINDS, FREE_TRIAL, promotion_kind_from_record
from core.storage import postgres as postgres_store, records as record_store
from core.storage._common import (
    _LOCK,
    _PLAN_CHECK_QUEUE_STALE_SECONDS,
    _PLAN_CHECK_STALE_SECONDS,
    _locked_row_by_email,
    _now,
    _patch_account,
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


def set_accounts_email_invalid(
    account_ids=None, *, invalid: bool, reason: str = "",
    expected_emails: Mapping[int, str] | None = None,
    icloud_account_id: str | None = None, source: str = "manual",
    execution_fence: Mapping | None = None,
) -> dict:
    """统一邮箱失效命令，不改变 OpenAI、Codex 或 Token 状态。"""
    from core.storage.email.validity import set_accounts_email_invalid as update

    return update(
        account_ids,
        invalid=invalid,
        reason=reason,
        expected_emails=expected_emails,
        icloud_account_id=icloud_account_id,
        source=source,
        execution_fence=execution_fence,
    )


def insert_account(
    *,
    email: str,
    access_token: str,
    totp_secret: str | None = None,
    user_id: str | None = None,
    user_name: str | None = None,
    plan_type: str | None = None,
    expires_at: str | None = None,
    device_id: str | None = None,
    proxy_used: str | None = None,
    email_source: str | None = None,
    extra: dict | None = None,
    chatgpt_session: dict | None = None,
    codex_status: str | None = None,   # success / failed / skipped / missing
    codex_error: str | None = None,    # 失败原因（仅 codex_status=failed 时有意义）
) -> int:
    """插入或更新注册成功账号，并在同一事务中收口关联邮箱素材。"""
    normalized_email = str(email or "").strip()
    if not normalized_email:
        raise ValueError("账号邮箱不能为空")

    # transaction() 自身也会防御性 init，但这里显式初始化保证新 worktree/新
    # schema 的首个查询不会在 _locked_row_by_email 处撞到尚未创建的表。
    record_store.init()
    with record_store.transaction() as conn:
        from core.storage.email.pool_repository import outlook_line
        from core.storage.email.validity import facts_for_address, lock_email_validity

        lock_email_validity(conn, shared=True)
        # 删除与注册成功共用池行→地址锁顺序，避免并发删除时互相等待。
        outlook_row = _locked_row_by_email(conn, record_store.OUTLOOK_POOL, normalized_email)
        record_store.advisory_xact_lock(conn, f"registered-account:{normalized_email.lower()}")
        existing = _locked_row_by_email(conn, record_store.ACCOUNTS, normalized_email)
        if (
            existing
            and not str(access_token or "").strip()
            and str(existing.get("access_token") or "").strip()
        ):
            raise RuntimeError("拒绝用空 access_token 覆盖已有 access token")
        now = _now()
        changes: dict[str, Any] = {
            "access_token": access_token,
            "updated_at": now,
        }
        optional = {
            "totp_secret": totp_secret,
            "user_id": user_id,
            "user_name": user_name,
            "plan_type": plan_type,
            "expires_at": expires_at,
            "device_id": device_id,
            "proxy_used": proxy_used,
            "email_source": email_source,
            "codex_status": codex_status,
            "codex_error": codex_error,
        }
        changes.update({key: value for key, value in optional.items() if value is not None})
        if extra:
            merged_extra = {**_account_extra(existing or {}), **extra}
            # A final registration checkpoint is authoritative for 2FA.  The
            # intermediate checkpoint intentionally leaves this marker behind,
            # but a later success must remove it instead of preserving stale
            # derived state through the generic metadata merge.
            twofa = extra.get("twofa")
            if isinstance(twofa, dict) and str(twofa.get("status") or "").strip().lower() == "success":
                merged_extra.pop("totp_setup_pending", None)
            changes["extra_json"] = json.dumps(
                merged_extra, ensure_ascii=False,
            )
        if chatgpt_session is not None:
            if not isinstance(chatgpt_session, dict):
                raise TypeError("chatgpt_session 必须是 /api/auth/session 返回的对象")
            changes["chatgpt_session"] = json.dumps(
                chatgpt_session, ensure_ascii=False,
            )

        if access_token:
            # expires_at 是 ChatGPT Session 到期时间；AT 自身到期时间来自 JWT exp，
            # 两者分开保存，避免页面和刷新调度误判。
            from core.accounts.plans.client import token_claims

            claims = token_claims(access_token)
            changes["token_expires_at"] = claims.get("token_expires_at")
            changes["token_expired"] = claims.get("token_expired")

        if outlook_row is not None:
            changes.update({
                "password": outlook_row.get("password"),
                "client_id": outlook_row.get("client_id"),
                "refresh_token": outlook_row.get("refresh_token"),
                "original_email_line": outlook_line(outlook_row),
            })

        if existing is None:
            email_facts = facts_for_address(normalized_email, source=str(email_source or ""), conn=conn)
            if email_facts["email_invalid"]:
                changes.update(email_facts)
            account_payload = {"email": normalized_email, "created_at": now, **changes}
            row_id = record_store.insert_row(record_store.ACCOUNTS, account_payload, conn=conn)
        else:
            row_id = int(existing["id"])
            record_store.patch_row(
                record_store.ACCOUNTS, row_id, changes, conn=conn,
            )

        from core.email.derivation import mark_registered

        address_id = mark_registered(normalized_email, row_id, conn=conn)
        if address_id is not None:
            record_store.patch_row(record_store.ACCOUNTS, row_id, {"email_address_id": address_id}, conn=conn)

        if outlook_row is not None:
            pool_changes: dict[str, Any] = {
                "status": "tombstone" if outlook_row.get("status") == "tombstone" else "used",
                "used_at": outlook_row.get("used_at") or now,
                "registered_account_id": row_id,
                "access_token": access_token,
                "completed_at": now,
            }
            if totp_secret:
                pool_changes["totp_secret"] = totp_secret
            record_store.patch_row(
                record_store.OUTLOOK_POOL, int(outlook_row["id"]), pool_changes, conn=conn,
            )

    return row_id


def update_account_codex_status(email: str, codex_status: str, codex_error: str | None = None) -> bool:
    """
    单独更新某账号的 codex_status / codex_error（手动补跑 Codex 时用）。
    返回是否找到该账号。
    """
    from core.storage.accounts.lifecycle import mark_codex_account_deactivated

    row = record_store.get_row_by(record_store.ACCOUNTS, "email", email, lower=True)
    if row is None:
        return False
    updated = _patch_account(int(row["id"]), {
        "codex_status": codex_status,
        "codex_error": codex_error,
        "updated_at": _now(),
    })
    if updated and str(codex_status or "").strip().lower() == "deactivated":
        mark_codex_account_deactivated(email, codex_error or "account_deactivated")
    return updated


def update_account_codex_operation_state(
    email: str,
    *,
    credential_state: str | None = None,
    execution_status: str | None = None,
    last_run_status: str | None = None,
    error: str | None = None,
    active_run_id: int | None = None,
) -> bool:
    """更新 Codex 三轴状态，同时维护旧 codex_status 的只读兼容语义。

    一次重新授权失败不能抹掉此前有效的凭证资产；因此仅凭证确认成功、明确过期或
    账号停用时才改变资产态。active_run_id=0 表示清空当前执行引用。
    """
    from core.storage.accounts.lifecycle import account_is_deactivated, mark_codex_account_deactivated

    row = record_store.get_row_by(record_store.ACCOUNTS, "email", email, lower=True)
    if row is None:
        return False
    changes: dict[str, Any] = {"updated_at": _now()}
    if credential_state is not None:
        # 账号停用是更高优先级的事实投影；任何旧 worker 的成功/有效回写
        # 都不能把它恢复成可用状态。恢复只能由重新授权/显式解封流程完成。
        if account_is_deactivated(row) and str(credential_state).strip().lower() != "deactivated":
            return False
        changes["codex_credential_state"] = str(credential_state)
    if execution_status is not None:
        changes["codex_execution_status"] = str(execution_status)
    if last_run_status is not None:
        changes["codex_last_run_status"] = str(last_run_status)
    if active_run_id is not None:
        changes["codex_active_run_id"] = None if int(active_run_id or 0) <= 0 else int(active_run_id)
    if error is not None or last_run_status == "success":
        changes["codex_error"] = error

    asset = str(credential_state if credential_state is not None else row.get("codex_credential_state") or "").lower()
    legacy = str(row.get("codex_status") or "").lower()
    result = str(last_run_status or "").lower()
    if asset == "valid":
        changes["codex_status"] = "success"
    elif asset == "pending_confirmation":
        changes["codex_status"] = "pending_confirmation"
    elif asset == "deactivated" or result == "deactivated":
        changes["codex_status"] = "deactivated"
    elif legacy != "success":
        if result in {"failed", "cancelled", "interrupted", "attention_required"}:
            changes["codex_status"] = "stopped" if result == "cancelled" else result
        elif execution_status in {"queued", "running", "cancelling"}:
            changes["codex_status"] = "retrying"
    updated = _patch_account(int(row["id"]), changes)
    if updated and (asset == "deactivated" or result == "deactivated"):
        mark_codex_account_deactivated(email, error or "account_deactivated")
    return updated


def _account_extra(row: dict) -> dict:
    raw = row.get("extra_json") or {}
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except (TypeError, ValueError):
            raw = {}
    return dict(raw) if isinstance(raw, dict) else {}


def _mutate_account_extra(
    email: str,
    mutate: Callable[[dict, dict], dict | None],
    *,
    sync_totp: bool = False,
) -> bool:
    """Read/modify metadata under one database row lock, including pool sync.

    JSONB merging protects distinct top-level fields but extra_json is itself
    one serialized object. Its read and write must share this transaction to
    preserve another process's password, MFA, or registration checkpoints.
    ``mutate`` only changes in-memory data and must not perform remote I/O.
    """
    with record_store.transaction() as conn:
        row = _locked_row_by_email(conn, record_store.ACCOUNTS, email)
        if row is None:
            return False
        extra = _account_extra(row)
        changes = mutate(row, extra)
        if changes is None:
            return True
        changed = record_store.patch_row(record_store.ACCOUNTS, int(row["id"]), {
            **changes,
            "extra_json": json.dumps(extra, ensure_ascii=False) if extra else None,
            "updated_at": _now(),
        }, conn=conn)
        if sync_totp and "totp_secret" in changes:
            # Keep lock ordering account -> pool, matching insert_account.
            pool = _locked_row_by_email(conn, record_store.OUTLOOK_POOL, email)
            if pool is not None:
                record_store.patch_row(
                    record_store.OUTLOOK_POOL, int(pool["id"]),
                    {"totp_secret": changes["totp_secret"]}, conn=conn,
                )
    return changed


def update_account_login_password(email: str, password: str, *, source: str = "post_registration",
                                  confirmed: bool = False) -> bool:
    """保存账号密码及确认状态；表单已提交时先保留候选。"""
    normalized = str(password or "").strip()
    if not normalized:
        return False

    def mutate(_row, extra):
        extra["account_password"] = normalized
        extra["account_password_state"] = "confirmed" if confirmed else "candidate"
        extra.pop("login_password", None)
        extra.pop("login_password_source", None)
        extra.pop("registration_password", None)
        return {}

    return _mutate_account_extra(email, mutate)


def update_account_email_verification_checkpoint(
    email: str,
    password: str,
    *,
    profile_metadata: dict | None = None,
) -> bool:
    """在行锁内更新待邮箱验证 checkpoint，不触碰已有 access token。"""
    normalized_password = str(password or "").strip()
    if not normalized_password:
        return False
    profile = dict(profile_metadata or {})
    with record_store.transaction() as conn:
        row = _locked_row_by_email(conn, record_store.ACCOUNTS, str(email or "").strip())
        if row is None or str(row.get("access_token") or "").strip():
            return False
        extra = _account_extra(row)
        extra.update({
            "account_password": normalized_password,
            "account_password_state": "candidate",
            "registration_checkpoint": "email_verification_pending",
            "registration_pending_reason": "email_otp_pending",
        })
        if profile:
            binding = extra.get("roxybrowser")
            binding = dict(binding) if isinstance(binding, dict) else {}
            binding.update(profile)
            extra["roxybrowser"] = binding
        record_store.patch_row(
            record_store.ACCOUNTS,
            int(row["id"]),
            {
                "extra_json": json.dumps(extra, ensure_ascii=False),
                "updated_at": _now(),
            },
            conn=conn,
        )
    return True


def update_account_roxy_profile(
    email: str,
    profile_id: str,
    *,
    retained: bool = True,
) -> bool:
    """Bind an account to a Roxy Profile without touching credentials."""
    normalized_profile = str(profile_id or "").strip()
    if not normalized_profile:
        return False

    def mutate(_row, extra):
        binding = extra.get("roxybrowser")
        binding = dict(binding) if isinstance(binding, dict) else {}
        binding.update({
            "profile_id": normalized_profile,
            "retained": bool(retained),
        })
        extra["roxybrowser"] = binding
        return {}

    return _mutate_account_extra(str(email or "").strip(), mutate)


def update_account_roxy_profile_window_name(email: str, window_name: str) -> bool:
    """Persist a display-only Roxy window name without changing the binding."""
    normalized_name = str(window_name or "").strip()[:200]
    if not normalized_name:
        return False

    def mutate(_row, extra):
        binding = extra.get("roxybrowser")
        binding = dict(binding) if isinstance(binding, dict) else {}
        binding["window_name"] = normalized_name
        extra["roxybrowser"] = binding
        return {}

    return _mutate_account_extra(str(email or "").strip(), mutate)


def update_account_password_capability(
    email: str,
    *,
    eligible: bool,
    reason: str | None = None,
    evidence: str | None = None,
) -> bool:
    """Persist the remote capability result without changing credentials."""
    capability = {
        "eligible": bool(eligible),
        "reason": str(reason or "")[:160],
        "checked_at": _now(),
    }
    if evidence:
        capability["evidence"] = str(evidence)[:160]

    def mutate(_row, extra):
        extra["account_password_capability"] = capability
        return {}

    return _mutate_account_extra(email, mutate)


def update_account_totp_secret(
    email: str,
    totp_secret: str,
    *,
    setup_pending: bool | None = None,
) -> bool:
    """只更新账号的 TOTP secret/设置检查点，并同步关联邮箱素材。"""
    secret = str(totp_secret or "").strip()
    if not secret:
        return False

    def mutate(_row, extra):
        if setup_pending is not None:
            if setup_pending:
                extra["totp_setup_pending"] = True
            else:
                extra.pop("totp_setup_pending", None)
                extra.pop("totp_pending_secret", None)
                extra.pop("totp_previous_secret", None)
                extra.pop("totp_rotation_disabled", None)
        return {"totp_secret": secret}

    return _mutate_account_extra(email, mutate, sync_totp=True)


def stage_account_totp_secret(email: str, totp_secret: str) -> bool:
    """Store a replacement TOTP secret without changing the active secret."""
    secret = str(totp_secret or "").strip()
    if not secret:
        return False

    def mutate(_row, extra):
        extra["totp_pending_secret"] = secret
        return {}

    return _mutate_account_extra(email, mutate)


def mark_account_totp_disabled_for_rotation(email: str) -> bool:
    """Record remote MFA disablement while preserving the old secret for audit."""

    def mutate(row, extra):
        old_secret = str(row.get("totp_secret") or "").strip()
        if old_secret:
            extra["totp_previous_secret"] = old_secret
        extra["totp_rotation_disabled"] = True
        return {"totp_secret": None}

    return _mutate_account_extra(email, mutate, sync_totp=True)


def clear_account_totp_pending(email: str) -> bool:
    """Discard an unactivated replacement TOTP secret."""

    def mutate(_row, extra):
        if "totp_pending_secret" not in extra:
            return None
        extra.pop("totp_pending_secret", None)
        return {}

    return _mutate_account_extra(email, mutate)


def update_account_twofa_status(email: str, status: str, message: str) -> bool:
    """更新账号 2FA 结果，并在成功时清除待激活检查点。"""
    normalized = str(status or "").strip().lower() or "failed"

    def mutate(_row, extra):
        extra["twofa"] = {
            "status": normalized,
            "ok": normalized == "success",
            "message": str(message or "")[:300],
        }
        if normalized == "success":
            extra.pop("totp_setup_pending", None)
        return {}

    return _mutate_account_extra(email, mutate)


def update_account_token_metadata(acc_id: int, access_token: str) -> bool:
    """只同步当前 AT 的 JWT 到期信息，不改动账号状态或 Token 内容。"""
    from core.accounts.plans.client import token_claims

    claims = token_claims(access_token)
    row = record_store.get_row(record_store.ACCOUNTS, int(acc_id))
    if row is None or str(row.get("access_token") or "").strip() != str(access_token or "").strip():
        return False
    expires_at = claims.get("token_expires_at")
    expired = claims.get("token_expired")
    if row.get("token_expires_at") == expires_at and row.get("token_expired") == expired:
        return True   # 内容没变就不写，避免无谓地触发一次兼容导出
    changed = record_store.claim_row(
        record_store.ACCOUNTS,
        acc_id,
        changes={
            "token_expires_at": expires_at,
            "token_expired": expired,
            "updated_at": _now(),
        },
        guard="BTRIM(COALESCE(data->>'access_token', '')) = %s",
        guard_params=(str(access_token or "").strip(),),
    )
    return changed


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
    from core.accounts.plans.client import token_claims

    claims = token_claims(normalized_token)
    account_id = None

    def mutate(row, extra):
        nonlocal account_id
        account_id = int(row["id"])
        extra["registration_checkpoint"] = "registered"
        extra.pop("registration_pending_reason", None)
        return {
            "access_token": normalized_token,
            "expires_at": expires_at if expires_at is not None else row.get("expires_at"),
            "token_expires_at": claims.get("token_expires_at"),
            "token_expired": claims.get("token_expired"),
            **(
                {"chatgpt_session": json.dumps(chatgpt_session, ensure_ascii=False)}
                if isinstance(chatgpt_session, dict)
                else {}
            ),
        }

    changed = _mutate_account_extra(normalized_email, mutate)
    if changed:
        from core.storage import db_legacy

        jobs = record_store.list_rows(
            record_store.JOBS,
            where='"account_id"=%s OR lower("email")=lower(%s)',
            params=(account_id, normalized_email),
            order_by="id",
        )
        for job in jobs:
            db_legacy._sync_operation_job(int(job["id"]))
    return changed


def sync_account_token_metadata(items: list[tuple[int, str]]) -> int:
    """批量回填 AT 到期信息，只 patch 仍持有该 Token 的目标账号。"""
    from core.accounts.plans.client import token_claims

    tokens = {int(acc_id): str(token or "").strip() for acc_id, token in items if str(token or "").strip()}
    if not tokens:
        return 0
    changed = 0
    for acc_id, token in tokens.items():
        row = record_store.get_row(record_store.ACCOUNTS, acc_id)
        if row is None or str(row.get("access_token") or "").strip() != token:
            continue
        claims = token_claims(token)
        expires_at = claims.get("token_expires_at")
        expired = claims.get("token_expired")
        if row.get("token_expires_at") == expires_at and row.get("token_expired") == expired:
            continue
        if record_store.claim_row(
            record_store.ACCOUNTS,
            acc_id,
            changes={
                "token_expires_at": expires_at,
                "token_expired": expired,
                "updated_at": _now(),
            },
            guard="data->>'access_token' = %s",
            guard_params=(token,),
        ):
            changed += 1
    return changed


def update_account_plan_check(
    acc_id: int | None = None,
    email: str | None = None,
    result: dict | None = None,
    *,
    conn=None,
) -> bool:
    """更新账号套餐、Go/Plus 优惠与额度查询结果。"""
    if conn is None:
        with record_store.transaction() as own:
            return update_account_plan_check(acc_id=acc_id, email=email, result=result, conn=own)
    result = result or {}
    row = (
        record_store.get_row(record_store.ACCOUNTS, int(acc_id), conn=conn, for_update=True)
        if acc_id is not None
        else record_store.get_row_by(record_store.ACCOUNTS, "email", email or "", lower=True, conn=conn, for_update=True)
    )
    if row is None:
        return False

    now = _now()
    ok = bool(result.get("ok"))
    checked_at = result.get("checked_at") or now
    changes: dict[str, Any] = {
        "plan_check_status": "success" if ok else "failed",
        "plan_check_ok": ok,
        "plan_checked_at": checked_at,
        "plan_check_completed_at": now,
        "plan_check_http_status": result.get("http_status"),
        "plan_check_error": None if ok else result.get("error"),
        "plan_check_deadline_at": None,
    }
    if "plan_check_country_results" in result:
        from core.accounts.plans.countries import public_country_results

        changes["plan_check_country_results"] = public_country_results(result["plan_check_country_results"])
    if "plan_check_countries" in result:
        changes["plan_check_countries"] = list(result.get("plan_check_countries") or [])
        changes["plan_check_partial"] = bool(result.get("plan_check_partial"))

    if result.get("account_id"):
        changes["account_id"] = result.get("account_id")
    # 查询失败只更新本次错误和网络信息，不覆盖上一次成功拿到的套餐、
    # Go/Plus 优惠及有效期，避免临时网络故障把真实权益清空。
    if ok:
        if result.get("current_plan_type"):
            changes["current_plan_type"] = result.get("current_plan_type")
            changes["plan_type"] = result.get("current_plan_type")
            if (row.get("archived") and _account_matches_plan_filter(changes, "plus")
                    and not _account_matches_plan_filter(row, "plus")):
                changes.update(archived=False, archived_at=None)
        for key in ("subscription_plan", "expires_at", "renews_at", "cancels_at",
                    "billing_period", "billing_currency"):
            if result.get(key) is not None:
                changes[f"plan_{key}" if key in {"expires_at", "renews_at", "cancels_at"} else key] = result.get(key)
        if result.get("has_active_subscription") is not None:
            changes["has_active_subscription"] = bool(result.get("has_active_subscription"))
        if result.get("is_delinquent") is not None:
            changes["is_delinquent"] = bool(result.get("is_delinquent"))
        for key in (
            "discount_type", "discount_amount", "discount_duration_num_periods",
            "discount_expires_at", "discount_cancellation_policy",
            "discount_promo_campaign_id", "last_purchase_origin_platform", "last_will_renew",
        ):
            if result.get(key) is not None:
                changes[key] = result.get(key)

        # 旧调用可能只更新套餐，只有实际提供优惠字段才替换 Plus 兼容字段。
        if "account_promotions" in result or "plus_discount_eligible" in result or any(
            key.startswith(("plus_promo_", "plus_trial_")) for key in result
        ):
            from core.storage.accounts.promotion_offers import LEGACY_OFFER_CHECKED_FIELD, LEGACY_OFFER_DURATION_FIELD

            promo_kind = promotion_kind_from_record(result)
            promo_eligible = promo_kind in ELIGIBLE_PROMO_KINDS
            raw_promo_periods = result.get("plus_promo_duration_num_periods")
            # 提升列仍使用原有整数。动态筛选另外保留新版字段的正小数。
            exact_periods = (
                raw_promo_periods
                if isinstance(raw_promo_periods, float) and raw_promo_periods > 0 and not raw_promo_periods.is_integer()
                else None
            )
            changes.update({
                LEGACY_OFFER_CHECKED_FIELD: checked_at,
                LEGACY_OFFER_DURATION_FIELD: exact_periods,
                "plus_promo_eligible": promo_eligible,
                "plus_promo_kind": promo_kind,
                "plus_discount_eligible": promo_kind == DISCOUNT,
                "plus_promo_campaign_id": result.get("plus_promo_campaign_id") or result.get("plus_trial_campaign_id"),
                "plus_promo_title": result.get("plus_promo_title") or result.get("plus_trial_title"),
                "plus_promo_summary": result.get("plus_promo_summary") or result.get("plus_trial_summary"),
                "plus_promo_discount_percentage": result.get("plus_promo_discount_percentage", result.get("plus_trial_discount_percentage")),
                "plus_promo_duration_num_periods": result.get("plus_promo_duration_num_periods", result.get("plus_trial_duration_num_periods")),
                "plus_promo_duration_period": result.get("plus_promo_duration_period") or result.get("plus_trial_duration_period"),
                "plus_promo_promotion_type": result.get("plus_promo_promotion_type"),
                "plus_promo_promotion_type_label": result.get("plus_promo_promotion_type_label") or result.get("plus_trial_promotion_type_label"),
                # 兼容旧字段；eligible 只保留真正免费试用语义。
                "plus_trial_eligible": promo_kind == FREE_TRIAL,
                "plus_trial_campaign_id": result.get("plus_trial_campaign_id"),
                "plus_trial_title": result.get("plus_trial_title"),
                "plus_trial_summary": result.get("plus_trial_summary"),
                "plus_trial_discount_percentage": result.get("plus_trial_discount_percentage"),
                "plus_trial_duration_num_periods": result.get("plus_trial_duration_num_periods"),
                "plus_trial_duration_period": result.get("plus_trial_duration_period"),
                "plus_trial_promotion_type_label": result.get("plus_trial_promotion_type_label"),
            })
        if "eligible_offer_ids" in result:
            changes["eligible_offer_ids"] = result["eligible_offer_ids"] or []
        changes.update({
            "plan_last_success_at": checked_at,
            "plan_last_success_result_json": json.dumps(result, ensure_ascii=False),
        })
        # 新调用显式返回空数组时可以清空过期优惠；未带新字段的旧调用
        # 则保留上次成功快照，避免兼容入口把已识别的 Go 优惠清掉。
        for key in ("account_promotions", "promotion_query_snapshot"):
            if key in result:
                changes[key] = result[key]
        # 额度是套餐查询的附带快照。额度接口偶发失败时保留上次成功的
        # 窗口和类型，只更新独立的失败状态，避免把真实额度清空。
        quota_status = result.get("quota_status")
        if quota_status:
            quota_checked_at = result.get("quota_checked_at") or checked_at
            changes.update({
                "quota_status": quota_status,
                "quota_checked_at": quota_checked_at,
                "quota_http_status": result.get("quota_http_status"),
            })
            if quota_status == "success":
                changes.update({
                    "quota_type": result.get("quota_type") or "未返回额度窗口",
                    "quota_windows": result.get("quota_windows") or [],
                    "quota_error": None,
                    "quota_last_success_at": quota_checked_at,
                })
            else:
                changes["quota_error"] = result.get("quota_error") or "额度查询失败"
    changes.update({
        "plan_check_proxy_mode": result.get("proxy_mode"),
        "plan_check_network_route": result.get("network_route"),
        "plan_check_proxy_used": result.get("proxy_used"),
        "plan_check_proxy_fallback_reason": result.get("proxy_fallback_reason"),
        "token_expired": result.get("token_expired"),
        "token_expires_at": result.get("token_expires_at"),
        "plan_check_result_json": json.dumps(result, ensure_ascii=False),
        "updated_at": now,
    })
    return _patch_account(int(row["id"]), changes, conn=conn)


def _account_matches_query(row: dict, q: str | None) -> bool:
    q = str(q or "").strip().lower()
    if not q:
        return True
    try:
        return q in "\n".join(str(v) for v in row.values()).lower()
    except Exception:
        return False


def _parse_iso_dt(value: str | None, end_of_day: bool = False) -> datetime | None:
    """宽松解析 ISO 日期/时间字符串；支持 YYYY-MM-DD 或完整 ISO；解析失败返回 None。

    end_of_day=True 时，纯日期（YYYY-MM-DD）按当天 23:59:59.999999 解析，
    用于 date_to 过滤（保证包含截止当天）；完整时间串原样返回。
    """
    if not value:
        return None
    text = str(value).strip()
    try:
        if len(text) == 10 and text[4] == "-":
            if end_of_day:
                return datetime.fromisoformat(text + "T23:59:59.999999")
            return datetime.fromisoformat(text + "T00:00:00")
        return datetime.fromisoformat(text)
    except Exception:
        return None


def _filtered_decorated_accounts(
    archived: str | bool | None = False,
    plan_filter: str | None = None,
    q: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[dict]:
    from core.storage import db_legacy

    rows = db_legacy._load_accounts()
    if archived in (True, "1", "true", "yes", "only"):
        rows = [r for r in rows if bool(r.get("archived"))]
    elif archived in ("all", "include"):
        pass
    else:
        rows = [r for r in rows if not bool(r.get("archived"))]
    decorated = [_decorate_account(r) for r in rows]
    decorated = [r for r in decorated if _account_matches_plan_filter(r, plan_filter)]
    decorated = [r for r in decorated if _account_matches_query(r, q)]
    # 按创建时间筛选（date_from/date_to 为 ISO 字符串或 YYYY-MM-DD）
    if date_from or date_to:
        d_from = _parse_iso_dt(date_from)
        d_to = _parse_iso_dt(date_to, end_of_day=True)
        if d_from or d_to:
            filtered = []
            for r in decorated:
                ct = _parse_iso_dt(str(r.get("created_at") or ""))
                if ct is None:
                    continue
                if d_from and ct < d_from:
                    continue
                if d_to and ct > d_to:
                    continue
                filtered.append(r)
            decorated = filtered
    return sorted(decorated, key=lambda x: int(x.get("id") or 0), reverse=True)


def list_account_plan_check_statuses(
    limit: int = 5000,
    offset: int = 0,
    archived: str | bool | None = False,
    plan_filter: str | None = None,
    q: str | None = None,
) -> dict:
    """返回不含 Token/邮箱密码的套餐查询轻量状态快照。"""
    fields = (
        "id", "email", "archived",
        "plan_type", "current_plan_type", "plus_trial_eligible",
        "plan_check_status", "plan_check_ok", "plan_check_error",
        "plan_check_trigger", "plan_check_queued_at", "plan_check_started_at",
        "plan_check_completed_at", "plan_checked_at", "plan_last_success_at",
        "quota_status", "quota_checked_at", "quota_http_status", "quota_error",
        "quota_type", "quota_windows", "quota_last_success_at",
        "plan_check_network_route", "plan_check_proxy_used", "plan_check_proxy_fallback_reason",
        "expires_at", "plan_expires_at", "plan_renews_at", "renews_at",
        "billing_period", "billing_currency", "discount_amount", "discount_type",
        "discount_expires_at", "discount_promo_campaign_id",
        "extract_link_status", "extract_link_ok", "extract_link_type",
        "extract_link_message", "extract_link_error",
        "extract_link_long_url", "extract_link_copy_paste",
        "extract_link_image_url_png", "extract_link_image_url_svg",
        "extract_link_expires_at",
        "codex_status", "codex_error",
    )
    with _LOCK:
        all_rows = _filtered_decorated_accounts(archived=archived, plan_filter=plan_filter, q=q)
        total = len(all_rows)
        limit = max(1, int(limit))
        offset = max(0, int(offset or 0))
        rows = all_rows[offset: offset + limit]
        items = []
        for row in rows:
            item = {"id": row.get("id"), "email": row.get("email")}
            for key in fields:
                value = row.get(key)
                if key in ("id", "email"):
                    continue
                if value is not None and value != "":
                    item[key] = value
            plan = str(row.get("current_plan_type") or row.get("plan_type") or "").lower()
            if not any(x in plan for x in ("plus", "pro", "team", "go")):
                for expire_key in ("expires_at", "plan_expires_at", "plan_renews_at", "renews_at"):
                    item.pop(expire_key, None)
            item["has_access_token"] = bool(str(row.get("access_token") or "").strip())
            items.append(item)
        latest = max((str(row.get("updated_at") or "") for row in all_rows), default="")
        # updated_at 目前只有秒级精度；一次快速查询可能在同一秒内完成
        # queued -> running -> success/failed，导致 revision 不变，前端跳过合并状态，
        # 页面就会一直停在“查询中”。把轻量状态本身纳入签名，保证状态变化可被轮询发现。
        revision_payload = json.dumps(
            [
                {
                    "id": row.get("id"),
                    "updated_at": row.get("updated_at"),
                    "plan_check_status": row.get("plan_check_status"),
                    "plan_check_ok": row.get("plan_check_ok"),
                    "plan_check_error": row.get("plan_check_error"),
                    "current_plan_type": row.get("current_plan_type"),
                    "plan_type": row.get("plan_type"),
                    "plus_trial_eligible": row.get("plus_trial_eligible"),
                    "quota_status": row.get("quota_status"),
                    "quota_checked_at": row.get("quota_checked_at"),
                    "quota_error": row.get("quota_error"),
                    "quota_type": row.get("quota_type"),
                    "quota_windows": row.get("quota_windows"),
                    "extract_link_status": row.get("extract_link_status"),
                    "codex_status": row.get("codex_status"),
                }
                for row in all_rows
            ],
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        revision_sig = hashlib.sha1(revision_payload.encode("utf-8")).hexdigest()[:12]
        return {"items": items, "total": total, "offset": offset, "limit": limit, "revision": f"{total}:{latest}:{revision_sig}"}


def list_accounts(
    limit: int = 500,
    offset: int = 0,
    archived: str | bool | None = False,
    plan_filter: str | None = None,
    q: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[dict]:
    """按筛选条件分页列出装饰后的账号列表。"""
    with _LOCK:
        rows = _filtered_decorated_accounts(
            archived=archived, plan_filter=plan_filter, q=q, date_from=date_from, date_to=date_to,
        )
        return rows[max(0, int(offset or 0)): max(0, int(offset or 0)) + max(1, int(limit))]


def list_accounts_page(
    limit: int = 50,
    offset: int = 0,
    archived: str | bool | None = False,
    plan_filter: str | None = None,
    q: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> dict:
    """返回分页后的账号列表及轻量版本签名。"""
    with _LOCK:
        rows = _filtered_decorated_accounts(
            archived=archived, plan_filter=plan_filter, q=q, date_from=date_from, date_to=date_to,
        )
        total = len(rows)
        limit = max(1, int(limit))
        offset = max(0, int(offset or 0))
        items = rows[offset: offset + limit]
        latest = max((str(row.get("updated_at") or "") for row in rows), default="")
        return {"items": items, "total": total, "offset": offset, "limit": limit, "revision": f"{total}:{latest}"}


def get_account(acc_id: int, *, conn=None, for_update: bool = False) -> dict | None:
    """按主键读取单个账号装饰读模型。"""
    # 单行查询而不是加载全表：get_retry_info 之类会对每条任务调一次，
    # 全表读会退化成 N+1。
    row = record_store.get_row(
        record_store.ACCOUNTS,
        int(acc_id),
        **({"conn": conn, "for_update": for_update} if conn is not None or for_update else {}),
    )
    return _decorate_account(row) if row else None


def get_account_by_email(email: str) -> dict | None:
    """按不区分大小写的邮箱读取单个账号装饰读模型。"""
    row = record_store.get_row_by(record_store.ACCOUNTS, "email", email, lower=True)
    return _decorate_account(row) if row else None


def get_account_chatgpt_session(acc_id: int) -> dict | None:
    """读取账号保存的完整 ChatGPT session；普通账号读模型不会携带它。"""
    row = record_store.get_row(record_store.ACCOUNTS, int(acc_id))
    if not row:
        return None
    value = row.get("chatgpt_session")
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError, json.JSONDecodeError):
            return None
    return dict(value) if isinstance(value, dict) else None


def update_account_note(acc_id: int, note: str) -> bool:
    """更新单个已注册账号备注。note 为空字符串时表示清空备注。"""
    now = _now()
    return _patch_account(acc_id, {
        "note": str(note or ""),
        "note_updated_at": now,
        "updated_at": now,
    })


def update_account_registration_proxy(
    acc_id: int,
    *,
    provider: str | None = None,
    region: str | None = None,
) -> bool:
    """保存账号注册时的代理来源和实际出口国家，供后续账号功能按地区申请新租约。"""
    if record_store.get_row(record_store.ACCOUNTS, int(acc_id)) is None:
        return False
    changes: dict[str, Any] = {"updated_at": _now()}
    if provider is not None:
        changes["registration_proxy_provider"] = str(provider or "").strip() or None
    if region is not None:
        normalized = str(region or "").strip().upper()
        changes["registration_proxy_region"] = normalized if len(normalized) == 2 else None
    return _patch_account(int(acc_id), changes)


@dataclass(frozen=True)
class RegistrationProxyBackfillPage:
    """完整处理到的账号位置，以及本页实际写过字段的账号数。"""

    scanned: int
    changed: int
    next_after_id: int | None
    exhausted: bool


def backfill_account_registration_proxy_context(
    *,
    limit: int | None = None,
    deadline: float | None = None,
    cancelled: Callable[[], bool] | None = None,
) -> int:
    """从历史成功注册任务补齐账号的代理来源/实际国家；已有值不覆盖。"""
    return _backfill_account_registration_proxy_context(
        paginated=False, after_id=None, limit=limit, deadline=deadline, cancelled=cancelled,
    ).changed


def backfill_account_registration_proxy_context_page(
    *,
    after_id: int | None,
    limit: int,
    deadline: float | None = None,
    cancelled: Callable[[], bool] | None = None,
) -> RegistrationProxyBackfillPage:
    """先取一页账号再补齐代理字段，部分完成的账号留给下一次重试。"""
    return _backfill_account_registration_proxy_context(
        paginated=True, after_id=after_id, limit=int(limit), deadline=deadline, cancelled=cancelled,
    )


def _backfill_account_registration_proxy_context(
    *,
    paginated: bool,
    after_id: int | None,
    limit: int | None,
    deadline: float | None,
    cancelled: Callable[[], bool] | None,
) -> RegistrationProxyBackfillPage:
    from psycopg.rows import dict_row

    if limit is not None:
        limit = int(limit)
        if limit <= 0:
            raise ValueError("backfill_limit_invalid")
    total_deadline = time.monotonic() + 5.0 if deadline is None else float(deadline)

    def stopped() -> bool:
        return (cancelled is not None and cancelled()) or time.monotonic() >= total_deadline

    if stopped():
        return RegistrationProxyBackfillPage(scanned=0, changed=0, next_after_id=after_id, exhausted=False)

    accounts_table = postgres_store.qualified(record_store.ACCOUNTS.name)
    jobs_table = postgres_store.qualified(record_store.JOBS.name)
    raw_provider = "NULLIF(a.data->>'registration_proxy_provider', '')"
    raw_region = "NULLIF(a.data->>'registration_proxy_region', '')"
    if paginated:
        # 先限制原始账号页，再检查字段与历史任务，避免稀疏的候选迫使查询遍历全表。
        # CTE 仅投影需要的两个代理字段，避免把整段大 JSONB data 复制进物化缓冲区。
        cursor_filter = "WHERE a.id > %s" if after_id is not None else ""
        account_page = f"""
            WITH account_page AS MATERIALIZED (
                SELECT a.id, a.email,
                       {raw_provider} AS account_provider,
                       {raw_region} AS account_region
                FROM {accounts_table} AS a
                {cursor_filter}
                ORDER BY a.id
                LIMIT %s
            )
        """
        accounts_source = "account_page"
        account_provider = "a.account_provider"
        account_region = "a.account_region"
        lateral_join = "LEFT JOIN"
        needs_proxy_context = f"({account_provider} IS NULL OR {account_region} IS NULL)"
        candidate_guard = f"{needs_proxy_context} AND "
        result_filter = ""
        can_fill = f"""(
            ({account_provider} IS NULL AND latest.proxy_provider IS NOT NULL)
            OR ({account_region} IS NULL AND LENGTH(latest.proxy_region) = 2)
        )"""
        eligibility_projection = f", {can_fill} AS can_fill"
        result_limit = ""
        params = (after_id, limit) if after_id is not None else (limit,)
    else:
        account_page = ""
        accounts_source = accounts_table
        account_provider = raw_provider
        account_region = raw_region
        lateral_join = "JOIN"
        needs_proxy_context = f"({account_provider} IS NULL OR {account_region} IS NULL)"
        candidate_guard = ""
        can_fill = f"""(
            ({account_provider} IS NULL AND latest.proxy_provider IS NOT NULL)
            OR ({account_region} IS NULL AND LENGTH(latest.proxy_region) = 2)
        )"""
        # 旧入口的批次只计入可补齐字段的候选。
        result_filter = f"WHERE {needs_proxy_context} AND {can_fill}"
        eligibility_projection = ""
        result_limit = "LIMIT %s" if limit is not None else ""
        params = (limit,) if limit is not None else ()

    # 每个账号分别按关联 ID 与规范邮箱查询最新候选，用较大的任务 ID 决定来源。
    candidate_fields = """
        job.id,
        NULLIF(BTRIM(job.data->>'proxy_provider'), '') AS proxy_provider,
        UPPER(NULLIF(BTRIM(job.data->>'proxy_region'), '')) AS proxy_region
    """
    has_proxy_context = """(
        NULLIF(BTRIM(job.data->>'proxy_provider'), '') IS NOT NULL
        OR LENGTH(BTRIM(job.data->>'proxy_region')) = 2
    )"""
    query = f"""
        {account_page}
        SELECT
            a.id,
            {account_provider} AS account_provider,
            {account_region} AS account_region,
            latest.proxy_provider,
            latest.proxy_region{eligibility_projection}
        FROM {accounts_source} AS a
        {lateral_join} LATERAL (
            (SELECT {candidate_fields}
             FROM {jobs_table} AS job
             WHERE {candidate_guard}job.account_id = a.id AND {has_proxy_context}
             ORDER BY job.id DESC
             LIMIT 1)
            UNION ALL
            (SELECT {candidate_fields}
             FROM {jobs_table} AS job
             WHERE {candidate_guard}NULLIF(BTRIM(a.email), '') IS NOT NULL
               AND LOWER(BTRIM(job.email)) = LOWER(BTRIM(a.email))
               AND {has_proxy_context}
             ORDER BY job.id DESC
             LIMIT 1)
            ORDER BY id DESC
            LIMIT 1
        ) AS latest ON TRUE
        {result_filter}
        ORDER BY a.id
        {result_limit}
    """
    # 查询和逐字段 claim 共用总预算，单次借连接和 SQL 等待最多 2 秒。
    with postgres_store.connect(
        row_factory=dict_row, deadline=min(total_deadline, time.monotonic() + 2.0),
    ) as conn, conn.cursor() as cur:
        cur.execute(query, params or None)
        accounts = cur.fetchall()

    scanned = 0
    changed = 0
    next_after_id = after_id
    for row in accounts:
        if stopped():
            break
        account_id = int(row["id"] or 0)
        if paginated and not row["can_fill"]:
            scanned += 1
            next_after_id = account_id
            continue
        provider = str(row["proxy_provider"] or "").strip()
        region = str(row["proxy_region"] or "").strip().upper()
        row_changed = False
        fields = (
            ("registration_proxy_provider", provider if not row["account_provider"] else ""),
            ("registration_proxy_region", region if not row["account_region"] and len(region) == 2 else ""),
        )
        for field, value in fields:
            if not value:
                continue
            if stopped():
                return RegistrationProxyBackfillPage(
                    scanned=scanned, changed=changed + int(row_changed),
                    next_after_id=next_after_id, exhausted=False,
                )
            with postgres_store.connect(
                deadline=min(total_deadline, time.monotonic() + 2.0),
            ) as conn:
                if record_store.claim_row(
                    record_store.ACCOUNTS,
                    account_id,
                    changes={field: value, "updated_at": _now()},
                    guard=f"COALESCE(data->>'{field}', '') = %s",
                    guard_params=("",),
                    conn=conn,
                ):
                    row_changed = True
        changed += int(row_changed)
        scanned += 1
        next_after_id = account_id
    return RegistrationProxyBackfillPage(
        scanned=scanned, changed=changed, next_after_id=next_after_id,
        exhausted=limit is not None and scanned == len(accounts) < limit,
    )


def update_accounts_note(account_ids: list[int] | None, note: str) -> tuple[list[dict], list[dict]]:
    """
    批量更新已注册账号备注。
    返回 (updated, skipped)，updated/skipped 元素含 id/email。
    """
    ids = {int(x) for x in (account_ids or []) if str(x).strip().lstrip("-").isdigit()}
    if not ids:
        return [], []
    now = _now()
    text = str(note or "")
    rows = record_store.patch_rows_where_returning(
        record_store.ACCOUNTS,
        changes={"note": text, "note_updated_at": now, "updated_at": now},
        where="id = ANY(%s)",
        params=(sorted(ids),),
    )
    rows.sort(key=lambda row: int(row.get("id") or 0))
    seen_ids = {int(row["id"]) for row in rows}
    updated = [
        {"id": int(row["id"]), "email": row.get("email"), "note": text, "note_updated_at": now}
        for row in rows
    ]
    skipped = [{"id": item, "reason": "账号不存在"} for item in sorted(ids - seen_ids)]
    return updated, skipped


def archive_account(acc_id: int, archived: bool = True) -> bool:
    """归档/取消归档单个已注册账号。归档不会删除 token，只影响默认账号列表查询。"""
    now = _now()
    changed = record_store.patch_row(record_store.ACCOUNTS, int(acc_id), {
        "archived": bool(archived),
        "archived_at": now if archived else None,
        "updated_at": now,
    })
    return changed


def archive_accounts(account_ids: list[int] | None, archived: bool = True) -> tuple[list[dict], list[dict]]:
    """批量归档/取消归档账号。返回 (updated, skipped)。"""
    ids = {int(x) for x in (account_ids or []) if str(x).strip().lstrip("-").isdigit()}
    if not ids:
        return [], []
    now = _now()
    rows = record_store.patch_rows_where_returning(
        record_store.ACCOUNTS,
        changes={
            "archived": bool(archived),
            "archived_at": now if archived else None,
            "updated_at": now,
        },
        where="id = ANY(%s)",
        params=(sorted(ids),),
    )
    rows.sort(key=lambda row: int(row.get("id") or 0))
    seen_ids = {int(row["id"]) for row in rows}
    updated = [
        {
            "id": int(row["id"]),
            "email": row.get("email"),
            "archived": bool(archived),
            "archived_at": now if archived else None,
        }
        for row in rows
    ]
    skipped = [{"id": item, "reason": "账号不存在"} for item in sorted(ids - seen_ids)]
    return updated, skipped


def count_accounts() -> int:
    """统计已注册账号总数。"""
    return record_store.count_rows(record_store.ACCOUNTS)


def delete_account(acc_id: int | None = None, email: str | None = None) -> bool:
    """删除一个已注册账号记录。"""
    deleted, _ = delete_accounts(
        account_ids=[acc_id] if acc_id is not None else None,
        emails=[email] if email else None,
    )
    return bool(deleted)


def delete_accounts(
    account_ids: list[int] | None = None,
    emails: list[str] | None = None,
) -> tuple[list[dict], list[dict]]:
    """
    批量删除已注册账号。
    返回 (deleted, skipped)，deleted 元素含 id/email。
    """
    ids = {int(x) for x in (account_ids or []) if str(x).strip().isdigit()}
    email_set = {(e or "").lower() for e in (emails or []) if e}
    clauses, params = [], []
    if ids:
        clauses.append("id = ANY(%s)")
        params.append(sorted(ids))
    if email_set:
        clauses.append("lower(email) = ANY(%s)")
        params.append(sorted(email_set))
    if not clauses:
        return [], []
    rows = record_store.delete_rows_where_returning(
        record_store.ACCOUNTS,
        where=" OR ".join(f"({clause})" for clause in clauses),
        params=params,
    )
    rows.sort(key=lambda row: int(row.get("id") or 0))
    deleted = [{"id": int(row["id"]), "email": row.get("email")} for row in rows]
    seen_ids = {int(row["id"]) for row in rows}
    seen_emails = {str(row.get("email") or "").lower() for row in rows}
    skipped = [{"id": item, "reason": "账号不存在"} for item in sorted(ids - seen_ids)]
    skipped += [{"email": item, "reason": "账号不存在"} for item in sorted(email_set - seen_emails)]
    return deleted, skipped
