"""账号批量操作的集合预检与同事务提交适配。"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime, timezone

from core.accounts.completion import completion_plan
from core.accounts.liveness import submission as live_submission
from core.accounts.plans import submission as plan_submission
from core.bulk_operations.catalog import normalize_parameters
from core.bulk_operations import preflight_policy
from core.bulk_operations.refresh_compatibility import (
    RETIRED_REASON, frozen_refresh_retired, is_explicit_retry, migration_receipt, new_run_context,
)
from core.storage.operations import policy as storage_policy
from core.storage.operations.bulk_execution_work import execution_work


_STAGE_SUBMISSIONS = {"plan_check": plan_submission, "token_refresh": live_submission}


class _ItemWaiting(Exception):
    pass


def _identity(target: Mapping) -> int:
    return int(target.get("account_id") or target.get("entity_id") or target.get("target_id") or 0)


def _target_round_id(target: Mapping) -> int:
    return int(target.get("target_round_id") or target.get("id") or 0)


def _settings(context: Mapping) -> dict:
    raw = context.get("config_snapshot") or {}
    return dict(raw) if isinstance(raw, Mapping) else {}


def _key(context: Mapping) -> str:
    operation = context.get("operation") or {}
    return str(context.get("operation_key") or context.get("action_key") or operation.get("key") or "")


def prepare_many(targets: Sequence[Mapping], *, context: Mapping, conn, preflight_only: bool = False) -> list[dict]:
    """三次集合查询读取账号、活跃 Run 和注册占用；返回材料仅在调用栈使用。"""
    conn = execution_work(conn)
    account_ids = sorted({_identity(target) for target in targets if _identity(target) > 0})
    if not account_ids:
        return [{"target": dict(target), "disposition": "not_executable", "reason_code": "account_missing"} for target in targets]
    key, snapshot = _key(context), _settings(context)
    if frozen_refresh_retired(key, snapshot):
        return [{"target": dict(target), "disposition": "not_executable",
                 "reason_code": RETIRED_REASON, "blocker_run_id": None} for target in targets]
    if preflight_only and key == "plan_check":
        return conn.plan_preflight(targets, settings=snapshot)
    accounts, active, jobs = conn.execution_facts(
        account_ids, narrow_accounts=preflight_only and key in {"token_refresh", "codex_retry"},
        ordered_runs=key == "plan_check")
    busy_accounts = {int(row.get("account_id") or 0) for row in jobs}
    busy_emails = {str(row.get("email") or "").strip().lower() for row in jobs}
    availability = {}
    prepared = []
    for target in targets:
        account = accounts.get(_identity(target))
        item = {"target": dict(target), "account": account, "disposition": "ready", "reason_code": None, "blocker_run_id": None}
        if key == "plan_check":
            item.update(preflight_policy.plan_check_result(
                account, blocker_run_id=(active.get(_identity(target)) or {}).get("id"),
                registration_busy=(_identity(target) in busy_accounts or str((account or {}).get("email") or "").strip().lower() in busy_emails),
                settings=snapshot))
            if item["disposition"] == "ready":
                item["operation_data"] = plan_submission.bulk_operation_data(
                    parameters=context.get("parameters") or {}, snapshot=snapshot,
                )
            prepared.append(item)
            continue
        if not account:
            item.update(disposition="not_executable", reason_code="account_missing")
        elif storage_policy.account_is_deactivated(account):
            item.update(disposition="not_executable", reason_code="account_deactivated")
        elif not str(account.get("email") or "").strip():
            item.update(disposition="not_executable", reason_code="account_email_missing")
        elif _identity(target) in active:
            item.update(disposition="waiting_account", reason_code="account_busy", blocker_run_id=int(active[_identity(target)]["id"]))
        elif _identity(target) in busy_accounts or str(account.get("email") or "").strip().lower() in busy_emails:
            item.update(disposition="waiting_account", reason_code="registration_in_progress")
        elif key == "token_refresh":
            reason, data = live_submission.prepare_bulk_refresh(account, snapshot=snapshot, availability=availability)
            if reason:
                item.update(disposition="not_executable", reason_code=reason)
            else:
                item["operation_data"] = data
        elif key in {"password_setup", "twofa_setup", "account_completion"}:
            from core.accounts import operation_settings
            from core.runtime.capabilities import account_setup_unavailable
            plan = completion_plan(account, snapshot)
            item["plan"] = plan
            steps = set(plan["missing_steps"]) if key == "account_completion" else {"password" if key == "password_setup" else "twofa"}
            scope = tuple(sorted(steps))
            if scope not in availability:
                availability[scope] = operation_settings.completion_deployment_unavailable(steps, snapshot) if key == "account_completion" else account_setup_unavailable(steps, snapshot)
            unavailable = availability[scope]
            if unavailable:
                item.update(disposition="not_executable", reason_code=unavailable.get("error_code") or "operation_unavailable")
            elif key == "account_completion" and not plan["missing_steps"]:
                item.update(disposition="not_executable", reason_code="completion_blocked" if plan["blocked"] else "already_satisfied")
            elif key == "password_setup" and any(value.get("step") == "password" for value in plan["blocked"]):
                item.update(disposition="not_executable", reason_code="password_setup_blocked")
        elif key == "codex_retry":
            from core.codex import operation_service
            if "codex" not in availability:
                unavailable = operation_service._deployment_unavailable(snapshot)
                enabled, _reason = operation_service._feature_ready(snapshot)
                availability["codex"] = unavailable, enabled
            unavailable, enabled = availability["codex"]
            if unavailable or not enabled:
                item.update(disposition="not_executable", reason_code=(unavailable or {}).get("error_code") or "operation_unavailable")
        prepared.append(item)
    return prepared


def preflight_many(targets: Sequence[Mapping], *, operation_key: str, settings: Mapping, conn) -> list[dict]:
    context = {**settings, "operation_key": operation_key}
    if "config_snapshot" not in context:
        context["config_snapshot"] = dict(settings)
    now = datetime.now(timezone.utc).isoformat()
    return [{"target_id": item["target"].get("id") or item["target"].get("target_id"),
             "status": "not_executable" if item["disposition"] == "not_executable" else item["disposition"],
             "reason_code": item["reason_code"], "checked_at": now, "blocker_run_id": item.get("blocker_run_id")}
            for item in prepare_many(targets, context=context, conn=conn, preflight_only=True)]


def _task_data(key: str, item: Mapping, context: Mapping | None = None) -> dict:
    data = {"bulk_target_round_id": _target_round_id(item["target"]), **(item.get("operation_data") or {})}
    if key in {"password_setup", "twofa_setup"}:
        data.update(steps=["password" if key == "password_setup" else "twofa"], task_trigger="manual_bulk", force_password_reset=False, force_twofa_change=False)
    elif key == "account_completion":
        plan = item["plan"]
        data.update(planned_steps=list(plan["missing_steps"]), configured_steps=list(plan["configured_steps"]), required_steps=list(plan["required_steps"]), blocked=list(plan["blocked"]), task_trigger="manual_bulk")
    return {**data, **migration_receipt(item, context)}


def submit_chunk(conn, targets: Sequence[Mapping], context: Mapping) -> list[dict]:
    """调用者持 control/target/account 锁；本函数不提交事务、不唤醒或执行远端。"""
    key, snapshot = _key(context), _settings(context)
    blocked = []
    if frozen_refresh_retired(key, snapshot):
        blocked = [{"target_round_id": _target_round_id(target), "disposition": "not_executed",
                    "reason_code": RETIRED_REASON, "blocker_run_id": None, "task_id": None,
                    "run_id": None, "step_key": key, "relation": "owned_root", "generation": 1}
                   for target in targets if not is_explicit_retry(target)]
        targets = [target for target in targets if is_explicit_retry(target)]
    if not targets:
        return blocked
    conn = execution_work(conn)
    context = new_run_context({**context, "parameters": normalize_parameters(key, context.get("parameters"))})
    snapshot = _settings(context)
    stage = _STAGE_SUBMISSIONS.get(key)
    prepared = prepare_many(targets, context=context, conn=conn)
    receipts = list(blocked)
    fresh = [item for item in prepared if item["disposition"] == "ready" and not item["target"].get("source_task_id")]
    fresh_receipts = _submit_fresh(conn, fresh, context) if fresh else {}
    retries = [item for item in prepared if item["disposition"] == "ready" and item["target"].get("source_task_id")]
    retry_receipts = {}
    if retries:
        retry_specs = [{
            "target_round_id": _target_round_id(item["target"]), "task_id": int(item["target"]["source_task_id"]),
            "account_id": int(item["account"]["id"]), "account": item["account"],
            "data": {**_task_data(key, item, context), "config_snapshot": snapshot},
        } for item in retries]
        retry_receipts = conn.retry_native(
            retry_specs, operation_key=key, stage=bool(stage),
        )
    for item in prepared:
        target = item["target"]
        receipt = {"target_round_id": _target_round_id(target), "disposition": item["disposition"], "reason_code": item["reason_code"],
                   "blocker_run_id": item.get("blocker_run_id"), "task_id": None, "run_id": None, "step_key": key, "relation": "owned_root", "generation": 1}
        if item["disposition"] != "ready":
            receipt["disposition"] = "waiting_account" if item["disposition"] == "waiting_account" else "not_executed"
            receipts.append(receipt)
            continue
        if not target.get("source_task_id"):
            receipts.append(fresh_receipts[_target_round_id(target)])
            continue
        if _target_round_id(target) in retry_receipts:
            receipt.update(retry_receipts[_target_round_id(target)])
            receipts.append(receipt)
            continue
        try:
            with conn.retry_item():
                account = item["account"]
                data = _task_data(key, item, context)
                source_task_id = int(target["source_task_id"])
                account_id = int(account["id"])
                queued_at = datetime.now(timezone.utc).isoformat()
                if stage:
                    claimed, queued_data = conn.claim_retry_stage(key, account_id, queued_at=queued_at)
                    if not claimed:
                        raise _ItemWaiting(stage.STAGE_BUSY_REASON)
                    data.update(queued_data)
                run = conn.retry_runtime_task(
                    source_task_id, trigger="manual_bulk_retry",
                    data={**data, "config_snapshot": snapshot},
                )
                run_id = int(run["id"])
                now = datetime.now(timezone.utc).isoformat()
                if stage:
                    conn.restore_retry_marker(key, account_id, queued_at=queued_at, submitted_at=now)
                elif key == "codex_retry":
                    changes = {"codex_execution_status": "queued", "codex_active_run_id": run_id, "updated_at": now}
                    if account.get("codex_status") != "success" and account.get("codex_credential_state") not in {"valid", "pending_confirmation"}:
                        changes["codex_status"] = "retrying"
                    conn.project_codex_retry(int(account["id"]), changes)
                receipt.update(disposition="created", task_id=source_task_id, run_id=run_id, reason_code=None)
        except _ItemWaiting as exc:
            receipt.update(disposition="waiting_account", reason_code=str(exc))
        except (LookupError, ValueError):
            receipt.update(disposition="not_executed", reason_code="operation_precondition_changed")
        receipts.append(receipt)
    return receipts


def _submit_fresh(conn, items: Sequence[Mapping], context: Mapping) -> dict[int, dict]:
    """共用集合写入；正常路径 SQL 数量不随目标数增长。"""
    key, snapshot = _key(context), _settings(context)
    eligible = list(items)
    output = {}
    now = datetime.now(timezone.utc).isoformat()
    stage = _STAGE_SUBMISSIONS.get(key)
    queued_data = {}
    if stage:
        allowed, busy_reason, queued_data = conn.claim_stage(
            key, [int(item["account"]["id"]) for item in eligible], queued_at=now,
        )
        for item in eligible:
            if int(item["account"]["id"]) not in allowed:
                target_id = _target_round_id(item["target"])
                output[target_id] = {
                    "target_round_id": target_id, "disposition": "waiting_account", "reason_code": busy_reason,
                    "blocker_run_id": None, "task_id": None, "run_id": None, "step_key": key, "relation": "owned_root", "generation": 1,
                }
        eligible = [item for item in eligible if int(item["account"]["id"]) in allowed]
    specs = []
    for item in eligible:
        target, account = item["target"], item["account"]
        specs.append({"task_type": key, "account_id": int(account["id"]), "email": str(account["email"]),
            "source_system": "webui_runtime" if key in {"password_setup", "twofa_setup", "account_completion"} else "native_operations",
            "source_id": f"bulk:{context['batch_id']}:{target.get('canonical_target_id') or target.get('member_target_id') or _target_round_id(target)}:{key}",
            "resource_family": "completion_coordinator" if key == "account_completion" else "openai_interactive",
            "data": {**_task_data(key, item, context), **queued_data, "config_snapshot": snapshot}})
    submitted = conn.create_runtime_tasks(specs)
    for item, receipt in zip(eligible, submitted, strict=True):
        target_id = _target_round_id(item["target"])
        output[target_id] = {"target_round_id": target_id, "disposition": "idempotent_owned" if receipt.get("reused") else "created",
            "task_id": receipt["task_id"], "run_id": receipt["run_id"], "reason_code": None, "blocker_run_id": None,
            "step_key": key, "relation": "owned_root", "generation": 1}
    if key == "codex_retry" and eligible:
        # 账号队列投影与Run同事务，资产态及旧成功结论独立保存。
        changes = [{"account_id": int(item["account"]["id"]), "run_id": receipt["run_id"]} for item, receipt in zip(eligible, submitted, strict=True)]
        conn.project_codex_queued(changes, now)
    return output


def retry_many(conn, targets: Sequence[Mapping], context: Mapping) -> list[dict]:
    return submit_chunk(conn, targets, context)
