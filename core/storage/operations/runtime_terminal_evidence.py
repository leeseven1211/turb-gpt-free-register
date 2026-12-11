"""终态收口所需的远端回执与账号证据。"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from core.storage import records as record_store
from core.storage.operations import common as _common
from core.storage.operations.remote_checkpoint import _remote_write_checkpoint

def _finish_deactivated_before_execution(
    run_id: int,
    *,
    execution_id: str | None = None,
    lease_token: str | None = None,
) -> dict:
    """将尚未跨越远端边界的 Run 收口为已停用。"""
    from core.storage.operations import runtime

    return runtime.finish_run(
        int(run_id),
        status="deactivated",
        message="账号已确认停用，队列任务未执行",
        error="账号已确认停用，队列任务未执行",
        result_summary={
            "status": "deactivated",
            "requested_status": "deactivated",
            "reason": "account_deactivated_before_execution",
            "remote_request_started": False,
        },
        execution_id=execution_id,
        lease_token=lease_token,
    )


def _confirmed_plan_refresh(run: dict, result_summary: dict) -> bool:
    """独立套餐后续查询失败不能推翻本 Run 已三证确认的 AT 刷新。"""
    refresh = result_summary.get("auto_refresh_at")
    if (run.get("task_type") != "plan_check" or run.get("source_system") != "native_operations"
            or run.get("resource_family") != "openai_interactive"
            or not isinstance(refresh, dict) or refresh.get("attempted") is not True
            or refresh.get("ok") is not True or refresh.get("reconcile_required") is True
            or result_summary.get("reconcile_required") is True
            or result_summary.get("manual_reconcile") is True
            or result_summary.get("outcome") in {"unknown", "request_unknown"}):
        return False
    data = _common._decode(run.get("data"))
    data = data if isinstance(data, dict) else {}
    intent = _remote_write_checkpoint(data)
    receipt = data.get("remote_receipt")
    receipt = receipt if isinstance(receipt, dict) else {}
    request_id = str(intent.get("request_id") or "")
    detail = receipt.get("detail")
    detail = detail if isinstance(detail, dict) else {}
    return bool(
        intent.get("action") == "token_refresh"
        and (intent.get("receipt_state") or intent.get("state")) == "confirmed"
        and receipt.get("action") == "token_refresh"
        and (receipt.get("receipt_state") or receipt.get("outcome")) == "confirmed"
        and request_id.startswith(f"token-refresh:{int(run['id'])}:")
        and receipt.get("request_id") == request_id
        and all(detail.get(key) is True for key in (
            "remote_result_confirmed", "local_business_writeback_confirmed", "local_readback_confirmed",
        ))
    )


def _confirmed_account_setup_partial(cur, run: dict, result_summary: dict) -> bool:
    """仅为步骤回执完整且成功项本地读回一致的协议补密码保留部分成功。"""
    if (run.get("source_system") != "webui_runtime" or run.get("task_type") not in {"account_setup_retry", "password_setup"}
            or run.get("resource_family") != "openai_interactive" or result_summary.get("password_driver") != "protocol"
            or result_summary.get("reconcile_required") is True or result_summary.get("manual_reconcile") is True
            or result_summary.get("outcome") in {"unknown", "request_unknown"}):
        return False
    data = _common._decode(run.get("data"))
    data = data if isinstance(data, dict) else {}
    steps = data.get("steps")
    if (not isinstance(steps, list) or not steps or "password" not in steps
            or any(step not in {"password", "twofa", "plan_check"} for step in steps)):
        return False
    intent = _remote_write_checkpoint(data)
    receipt = data.get("remote_receipt")
    receipt = receipt if isinstance(receipt, dict) else {}
    detail = receipt.get("detail")
    detail = detail if isinstance(detail, dict) else {}
    evidence = detail.get("setup_step_receipts")
    if (intent.get("action") != "account_setup" or receipt.get("action") != "account_setup"
            or receipt.get("receipt_state") != "confirmed" or not intent.get("request_id")
            or receipt.get("request_id") != intent.get("request_id") or not isinstance(evidence, list)
            or evidence != result_summary.get("setup_step_receipts") or len(evidence) != len(set(steps))):
        return False
    completed = set()
    failed = set()
    for item in evidence:
        if not isinstance(item, dict) or item.get("step") not in set(steps):
            return False
        if item.get("ok") is True and item.get("receipt_state") == "confirmed":
            completed.add(item["step"])
        elif item.get("ok") is False and item.get("receipt_state") in {"rejected", "not_submitted"}:
            failed.add(item["step"])
        else:
            return False
    if not completed or not failed or completed & failed or completed | failed != set(steps):
        return False
    account = (_common._settlement_account(cur, int(run.get("account_id") or 0))
               if _common.current_settlement_domain() is not None else
               record_store.get_row(record_store.ACCOUNTS, int(run.get("account_id") or 0), conn=cur.connection))
    if not account:
        return False
    extra = _common._decode(account.get("extra_json"))
    extra = extra if isinstance(extra, dict) else {}
    for step in completed:
        if step == "password" and not any(str(extra.get(key) or account.get(key) or "").strip() for key in (
                "account_password", "login_password", "registration_password")):
            return False
        if step == "twofa" and (not str(account.get("totp_secret") or "").strip() or extra.get("totp_setup_pending")):
            return False
        if step == "plan_check" and account.get("plan_check_status") != "success":
            return False
    return True


def _password_change_pending_closeout(run: dict, result_summary: dict) -> bool:
    """识别已确认密码但收尾未完成的手动改密结果。

    只有本 Run 已持久化、且与 remote intent 关联的密码回执才能改变
    password_change 的终态收口。其它账号配置、注册和远端写入仍必须遵守
    通用的未知回执保护。
    """
    if str(run.get("task_type") or "") not in {"password_change", "password_reset_required"}:
        return False

    def _pending(value: Any) -> bool:
        if not isinstance(value, Mapping):
            return False
        remote_confirmed = value.get("remote_password_confirmed") is True or (
            str(value.get("password_reset") or "").strip().lower() == "confirmed"
            and value.get("password_confirmed") is True
        )
        return remote_confirmed and value.get("completion_pending") is True

    def _candidates(value: Any) -> list[Mapping[str, Any]]:
        found: list[Mapping[str, Any]] = []
        if not isinstance(value, Mapping):
            return found
        found.append(value)
        password_setup = value.get("password_setup")
        if isinstance(password_setup, Mapping):
            found.append(password_setup)
        step_results = value.get("step_results")
        if isinstance(step_results, Mapping):
            password = step_results.get("password")
            if isinstance(password, Mapping):
                found.append(password)
        setup_step_results = value.get("setup_step_results")
        if isinstance(setup_step_results, (list, tuple)):
            for item in setup_step_results:
                if (
                    isinstance(item, Mapping)
                    and str(item.get("step") or "") == "password"
                    and isinstance(item.get("result"), Mapping)
                ):
                    found.append(item["result"])
        return found

    if not any(_pending(value) for value in _candidates(result_summary)):
        return False
    data = _common._decode(run.get("data"))
    data = data if isinstance(data, Mapping) else {}
    intent = _remote_write_checkpoint(data)
    receipt = data.get("remote_receipt")
    if not isinstance(receipt, Mapping):
        return False
    receipt_state = str(
        receipt.get("receipt_state") or receipt.get("outcome") or ""
    ).strip().lower()
    if receipt_state not in {"local_commit_required", "confirmed"}:
        return False
    intent_action = str(intent.get("action") or "").strip()
    receipt_action = str(receipt.get("action") or "").strip()
    intent_request_id = str(intent.get("request_id") or "").strip()
    receipt_request_id = str(receipt.get("request_id") or "").strip()
    if (
        not intent_action
        or not receipt_action
        or receipt_action != intent_action
        or not intent_request_id
        or not receipt_request_id
        or receipt_request_id != intent_request_id
        or str(intent.get("receipt_state") or intent.get("state") or "").strip().lower()
        != receipt_state
    ):
        return False
    detail = receipt.get("detail")
    if not isinstance(detail, Mapping) or not _pending(detail):
        return False
    if receipt_state == "confirmed" and not all(
        detail.get(key) is True
        for key in ("local_business_writeback_confirmed", "local_readback_confirmed")
    ):
        return False
    return True
