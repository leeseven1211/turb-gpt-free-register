"""在注册任务所属线程上确认持久化检查点并协调套餐查询。"""
from __future__ import annotations

import time
from dataclasses import replace

from . import bridge
from .registration_postprocess import dispatch_checkpoint_prepare


class _RegistrationWait:
    def __init__(self, check_cancel, deadline):
        self.check_cancel = check_cancel
        self.deadline = deadline

    def checkpoint(self, _message=""):
        if self.check_cancel:
            self.check_cancel()
        if time.monotonic() >= self.deadline:
            raise bridge.SentinelRsFailed("sentinel-rs 注册超时", exit_code=None, diagnostics="")


def _wait_for_plan_slot(hooks, check_cancel, deadline):
    from core.accounts.plans import service as plans
    from core.accounts.plans.registration_execution import capture_native_plan_reference

    account = hooks.get("saved_account")
    references = hooks.setdefault("plan_references", [])
    if not account or references or not hooks.get("plan_enabled"):
        raise bridge.SentinelRsResultInvalid("套餐申请与注册阶段不一致")
    wait = _RegistrationWait(check_cancel, deadline)
    wait.checkpoint()
    try:
        plans._wait_for_rate_slot(
            deadline_at=time.time() + (deadline - time.monotonic()), operation_context=wait,
        )
    except TimeoutError as exc:
        raise bridge.SentinelRsFailed("sentinel-rs 注册超时", exit_code=None, diagnostics="") from exc
    reference = capture_native_plan_reference(hooks["saved_account_id"], account.access_token)
    wait.checkpoint()
    references.append(reference)


def matches_delivery(session, account):
    """收到会话时只接受能与本次临时账号核对的身份。"""
    if not isinstance(session, dict) or session.get("accessToken") != account.access_token:
        return False
    user = session.get("user")
    email = str(user.get("email") or "").strip() if isinstance(user, dict) else ""
    return not email or email.casefold() == account.email.strip().casefold()


def dispatch_registration_checkpoint(
    data, hooks, *, request, native_post, device_snapshot, check_cancel, deadline,
):
    """核心账号必须来自同一任务的临时交付记录，不能只凭协议中的 AT 写入。"""
    kind = str(data.get("kind") or "password")
    challenge = str(data.get("challenge_id") or "").strip()
    address = str(data.get("email") or "").strip()
    if not challenge or (kind != "plan_slot" and address.casefold() != request.email.casefold()):
        raise bridge.SentinelRsResultInvalid("注册检查点与任务身份不一致")
    if kind in {"password", "totp"}:
        if kind == "totp" and callable(hooks.get("persist_core")) and not hooks.get("saved_account"):
            raise bridge.SentinelRsResultInvalid("核心账号未确认，拒绝继续 2FA")
        return dispatch_checkpoint_prepare(data, hooks)
    if kind == "core":
        account = bridge._read_account(request.workdir / "accounts.db", request.email)
        if (not account or account.status != "registered" or not account.access_token.strip()
                or not account.password.strip() or not callable(hooks.get("persist_core"))):
            raise bridge.SentinelRsResultInvalid("核心账号尚未写入临时交付记录")
        session = native_post.get("session")
        if not matches_delivery(session, account):
            raise bridge.SentinelRsResultInvalid("原生会话与临时交付记录不一致")
        saved = hooks.get("saved_account")
        if saved is None:
            account = replace(
                account, device_snapshot=device_snapshot or account.device_snapshot,
                native_session=session, native_device_id=native_post.get("device_id") or "",
                native_cookies=native_post.get("cookies") or (),
            )
            account_id = hooks["persist_core"](account)
            if not account_id:
                raise bridge.SentinelRsResultInvalid("核心账号未确认落库")
            hooks.update(saved_account_id=account_id, saved_account=account)
        elif saved.access_token != account.access_token or saved.password != account.password:
            raise bridge.SentinelRsResultInvalid("重复检查点的核心账号不一致")
    elif kind == "plan_slot":
        _wait_for_plan_slot(hooks, check_cancel, deadline)
    else:
        raise bridge.SentinelRsResultInvalid("未知的注册检查点")
    return {"challenge_id": challenge, "persisted": True}


def persist_plan_event(data, hooks, request):
    """收到套餐结果就写回，2FA 中断也保留已完成的查询和凭据观察。"""
    from core.accounts.plans.registration_execution import persist_native_registration_plan_check
    from core.operations.task_gateway import OperationLeaseLost
    from core.registration.service import StopRequested

    account = hooks.get("saved_account")
    if not account or not hooks.get("plan_enabled") or "saved_plan" in hooks:
        return
    payload = dict(data, _request_references=tuple(hooks.get("plan_references", ())))
    try:
        result = persist_native_registration_plan_check(
            account_id=hooks["saved_account_id"], email=request.email,
            access_token=account.access_token, proxy=request.proxy, native_plan=payload,
        )
        hooks["saved_plan"] = dict(result or {})
    except (StopRequested, OperationLeaseLost):
        raise
    except Exception as exc:
        bridge.logger.warning("Rust 套餐结果保存失败：type=%s", type(exc).__name__)
        hooks["saved_plan"] = {"ok": False, "error": "套餐结果保存失败"}
