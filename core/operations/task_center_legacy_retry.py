"""任务中心历史账号来源的集合预检和新任务重建。"""
from __future__ import annotations

import uuid

from core import db
from core.accounts import bulk_submission as account_submission
from core.operations import run_log, task_gateway
from core.storage import records
from core.storage.email.bulk_mutations import _patch_many
from core.storage.operations import bulk_submission
from core.storage.operations import task_center_legacy_retry as legacy_storage
from core.storage.registration import operation_sources

_OPERATIONS = {
    "live_check": "live", "token_refresh": "token", "plan_check": "plan",
    "account_setup_retry": "setup", "password_setup": "password", "password_change": "password_change",
    "password_reset_required": "password_reset",
    "twofa_setup": "twofa", "twofa_change": "twofa_change", "account_completion": "complete",
}
_CHUNK_SIZE = 500


def _reply(payload):
    result = dict(payload)
    result.setdefault("ok", bool(result.get("accepted")))
    return result, 409 if result.get("busy") else 202 if result.get("accepted") else 400


def select_retries(tasks, *, excluded=()):
    """按单项入口优先级纯分类，并保留用户输入顺序。"""
    from core.operations import action_service

    selected = {}
    for task_id, task in tasks.items():
        if (task_id in excluded or task.get("_managed_target_round_id")
                or task_gateway.operation_is_deactivated(task)
                or task.get("status") in action_service.active_operation_statuses):
            continue
        handler = task_gateway.operation_action(task.get("task_type") or "", "retry",
            source_system=task.get("source_system"))
        if (handler is not None or task.get("source_system") == "native_operations" and task.get("task_type") == "codex_retry"
                or action_service._registration_retry_job_id(task) is not None):
            continue
        runs = task.get("runs") or []
        last = runs[-1] if runs else {}
        source_id = str(last.get("source_id") or "")
        if last.get("source_system") == "account_action_tasks" and source_id.isdigit():
            selected[task_id] = int(source_id)
    return selected


def read_sources(conn, selected):
    return legacy_storage.read_sources(conn, selected)


def classify_sources(sources, accounts):
    regular, mail, refresh, replies = {}, {}, {}, {}
    for task_id, row in sources.items():
        if not row:
            replies[task_id] = ({"ok": False, "error": "任务实例不存在"}, 404)
        elif row.get("status") in {"queued", "running"}:
            replies[task_id] = ({"ok": False, "error": "任务仍在执行"}, 409)
        elif not (account := accounts.get(int(row.get("account_id") or 0))):
            replies[task_id] = ({"ok": False, "error": "关联账号不存在"}, 404)
        elif db.account_is_deactivated(account):
            replies[task_id] = ({"ok": False, "deactivated": True, "error": "账号已废号，不能重跑"}, 409)
        elif row["task_type"] == "deactivation_mail":
            mail[task_id] = row
        elif row["task_type"] == "codex_token_refresh":
            refresh[task_id] = row
        elif row["task_type"] in {*_OPERATIONS, "codex_retry"}:
            regular[task_id] = row
        else:
            replies[task_id] = ({"ok": False, "error": "该任务类型暂不支持重跑"}, 400)
    return {"regular": regular, "mail": mail, "refresh": refresh, "replies": replies}


def _stage(spec):
    kind = spec["task_type"]
    return ("plan_check" if kind == "plan_check" else "live_check"
        if kind in {"live_check", "token_refresh"} else None)


def _stage_busy(stage):
    return _reply({"accepted": False, "busy": True, "error": "该账号正在查询套餐" if stage == "plan_check"
        else "该账号正在查活"})


def create_specs_many(conn, specifications):
    """大集合每条写入语句最多 500 项，所有分块仍属于调用方同一事务。"""
    rows, created = list(specifications), []
    for offset in range(0, len(rows), _CHUNK_SIZE):
        created.extend(bulk_submission.create_specs(rows[offset:offset + _CHUNK_SIZE], conn=conn))
    return created


def prepare_regular(conn, tasks, accounts, logger):
    """完成原 submit 资格检查；阶段被拒绝项不能预占资源族。"""
    output, specs, captures = {}, {}, {}
    if not tasks:
        return {"specs": specs, "replies": output}
    account_ids = sorted({int(row["account_id"]) for row in tasks.values()})
    active = legacy_storage.active_runs_by_resource(conn, account_ids)
    complete = {int(row["account_id"]) for row in tasks.values() if row["task_type"] == "account_completion"}
    registration_ids, registration_emails = set(), set()
    if complete:
        emails = [str(accounts[number].get("email") or "").strip().lower() for number in complete if number in accounts]
        registration_ids, registration_emails = operation_sources.active_completion_registration(
            conn, sorted(complete), emails)
    for task_id, task in tasks.items():
        account = accounts.get(int(task["account_id"]))
        if not account:
            output[task_id] = ({"ok": False, "error": "关联账号不存在"}, 404)
            continue
        family = "completion_coordinator" if task["task_type"] == "account_completion" else "openai_interactive"
        blocker = active.get((account["id"], family))
        if blocker:
            output[task_id] = _reply({"accepted": False, "busy": True,
                "error": "该账号已有排队或运行中的账号操作", **blocker})
            continue
        if task["task_type"] == "account_completion" and (account["id"] in registration_ids
                or str(account.get("email") or "").strip().lower() in registration_emails):
            output[task_id] = _reply({"accepted": False, "busy": True,
                "error": "该账号仍有注册任务正在执行，请等待结束后补全账号"})
            continue
        try:
            spec, rejection = _prepare(task, account, captures)
        except Exception as exc:
            logger.exception("历史来源重跑预检失败：task_id=%s", task_id)
            output[task_id] = ({"ok": False, "error": f"重试入口异常：{type(exc).__name__}: {exc}"}, 503)
            continue
        if rejection:
            output[task_id] = _reply(rejection)
        else:
            specs[task_id] = spec
    for stage in ("plan_check", "live_check"):
        candidates = [spec["account_id"] for spec in specs.values() if _stage(spec) == stage]
        if not candidates:
            continue
        allowed = legacy_storage.available_stage_accounts(conn, stage, candidates)
        for task_id, spec in list(specs.items()):
            if _stage(spec) == stage and spec["account_id"] not in allowed:
                output[task_id] = _stage_busy(stage)
                specs.pop(task_id)
    return {"specs": specs, "replies": output}


def commit_regular(conn, selected, accounts):
    """仅为统一仲裁选中的赢家集合写入阶段和 Task/Run。"""
    output, eligible = {}, {}
    for stage in ("plan_check", "live_check", None):
        candidates = {task_id: spec for task_id, spec in selected.items() if _stage(spec) == stage}
        if not candidates:
            continue
        allowed = {spec["account_id"] for spec in candidates.values()}
        if stage is not None:
            allowed = legacy_storage.queue_stage(conn, stage, candidates.values())
        for task_id, spec in candidates.items():
            if spec["account_id"] in allowed:
                eligible[task_id] = spec
            else:
                output[task_id] = {"accepted": False, "busy": True, "error": _stage_busy(stage)[0]["error"]}
    created = create_specs_many(conn, eligible.values())
    changes = {}
    for task_id, spec, item in zip(eligible, eligible.values(), created, strict=True):
        output[task_id] = item
        if spec["task_type"] == "codex_retry":
            account = accounts[spec["account_id"]]
            asset, legacy = str(account.get("codex_credential_state") or "").lower(), str(account.get("codex_status") or "").lower()
            status = "success" if asset == "valid" else "pending_confirmation" if asset == "pending_confirmation" else (
                "deactivated" if asset == "deactivated" else "success" if legacy == "success" else "retrying")
            changes[account["id"]] = {"codex_execution_status": "queued",
                "codex_active_run_id": item["run_id"], "codex_status": status}
    patches = list(changes.items())
    for offset in range(0, len(patches), _CHUNK_SIZE):
        _patch_many(conn, records.ACCOUNTS, dict(patches[offset:offset + _CHUNK_SIZE]))
    logs = legacy_storage.run_log_paths(conn, [row["run_id"] for row in created]) if created else []
    return output, logs


def finish_regular(logs):
    for log in logs:
        run_log.append(log["log_file"], level="INFO", message="任务已加入队列",
            task_id=log["task_id"], run_id=log["id"], stage="queued", event_type="run.queued")


def accept_mail(tasks):
    from core.operations import action_service

    if not tasks:
        return {}
    result = action_service.deactivation_mail_service.enqueue_bulk(
        list(dict.fromkeys(int(row["account_id"]) for row in tasks.values())), trigger="manual_retry")
    replies = {}
    for field in ("started", "busy", "skipped"):
        for item in result.get(field) or []:
            account_id = int(item.get("account_id") or item.get("id") or 0)
            replies[account_id] = _reply({**item, "accepted": field == "started",
                "busy": field == "busy", "error": item.get("error") or item.get("reason")})
    return {task_id: replies.get(int(row["account_id"]),
        ({"ok": False, "error": "没有可扫描的账号"}, 400)) for task_id, row in tasks.items()}


def accept_retries(tasks, *, excluded=(), request_key=None, operation_logger=None):
    from core.operations.task_center_retry_wave import accept_retries as accept_wave
    return accept_wave(tasks, excluded=excluded, request_key=request_key,
        operation_logger=operation_logger, include_native=False)

def _prepare(task, account, captures):
    from core.operations import action_service

    kind = task["task_type"]
    operation = _OPERATIONS.get(kind)
    trigger = "token_refresh_manual_retry" if kind == "token_refresh" else "manual_retry_completion" if kind == "account_completion" else "manual_retry"
    email = str(account.get("email") or "").strip()
    if operation:
        if operation not in captures:
            captures[operation] = account_submission._capture(operation)
        raw, allowlist, settings = captures[operation]
        parameters = {}
        if operation in {"live", "token"}:
            parameters["proxy_source"] = action_service.live_check_service._captured_proxy_source(
                "token-refresh" if operation == "token" else "live-check")
        data, rejected = account_submission._prepare(account, operation=operation, trigger=trigger,
            parameters=parameters, settings=settings, raw_snapshot=raw)
        if data is None:
            return None, {"accepted": False, **rejected, "error": rejected.get("error") or rejected.get("reason") or rejected.get("message")}
        source = "webui_runtime" if operation in {*account_submission._SETUP, "complete"} else "native_operations"
        prefix = "account-completion" if operation == "complete" else "account-setup" if source == "webui_runtime" else "maintenance:" + kind
        return {"task_type": kind, "account_id": account["id"], "email": email,
            "source_system": source, "source_id": f"{prefix}:{account['id']}:{uuid.uuid4().hex}",
            "resource_family": "completion_coordinator" if operation == "complete" else "openai_interactive",
            "trigger": trigger, "data": data, "config_snapshot": raw, "config_allowlist": allowlist}, None
    service = action_service.codex_operation_service
    if "codex" not in captures:
        raw = service._config_snapshot()
        unavailable = service._deployment_unavailable(raw)
        if not unavailable:
            enabled, reason = service._feature_ready(raw)
            if not enabled:
                unavailable = {"accepted": False, "unavailable": True, "feature": "codex_retry", "error": reason}
        captures["codex"] = raw, unavailable
    raw, unavailable = captures["codex"]
    return (None, unavailable) if unavailable else ({"task_type": kind, "account_id": account["id"], "email": email,
        "source_system": "native_operations", "source_id": uuid.uuid4().hex,
        "resource_family": "openai_interactive", "trigger": trigger,
        "data": {}, "config_snapshot": raw, "config_allowlist": tuple(raw)}, None)
