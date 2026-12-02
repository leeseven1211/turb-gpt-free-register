"""Team 在既有执行边界记录的观察及固定子 Run 摘要。"""
from collections.abc import Mapping
import logging

from core.operations.diagnostics.adapters.aggregates import (
    GAP, aggregate_observation, child_cause, detail_reference, known_code, problem, public_id,
)
from core.operations.diagnostics.legacy import identifier, request_observation

logger = logging.getLogger(__name__)


def failure(info, stage, *, exception, action=None):
    inner = info.get("auth_diagnostics") or info.get("request_diagnostics") or {}
    record = dict(inner)
    if record.get("request_path") in {"/api/auth/session", "/backend-api/accounts/check/v4-2023-04-27"}:
        record.setdefault("operation", "team_auth")
    request_code, operation, fields = request_observation(record)
    auth_error = record.get("auth_error")
    remote_code = record.get("remote_code") or (auth_error.get("code") if isinstance(auth_error, Mapping) else None)
    if operation == "team_auth" and fields.get("http_status") == 401 and remote_code == "token_revoked":
        request_code = "team_auth_token_revoked"
    code = known_code(request_code, info.get("cause_code"), info["code"])
    fields.setdefault("exception_type", type(exception).__name__)
    fields["upstream_code"] = identifier(remote_code or info.get("cause_code") or info.get("code"))
    return {"primary": problem(code, component="openai_auth" if operation else "team",
                               stage=identifier(info.get("auth_stage")) or stage, operation=operation, fields=fields),
            "last_observed_stage": stage, "actions": [action] if action else []}


def action(operation, request_id, *, submitted, response=None, business=None, local=None):
    return {"operation": operation, "request_id": request_id,
            "submission": "submitted" if submitted else "not_submitted",
            "response": response or ("unobserved" if submitted else "not_applicable"),
            "business_result": business or ("unconfirmed" if submitted else "not_applicable"),
            "local_result": local or "unobserved", "evidence_ref": {"kind": "run_result"}}


def failed_action(operation, request_id, exception, *, started, returned=False, confirmed=False,
                  rejected=False, local=None):
    """分别记录实际响应与业务确认；旧控制用的 rejected 不决定全部事实。"""
    details = getattr(exception, "details", None)
    details = details if isinstance(details, Mapping) else {}
    auth_only = bool(details.get("auth_stage") or details.get("auth_diagnostics")) or details.get("request_path") in {
        "/api/auth/session", "/backend-api/accounts/check/v4-2023-04-27",
    }
    prior_write = details.get("action_submitted") is True
    read_response = details.get("request_method") in {"GET", "HEAD"}
    submitted = bool(started and (returned or confirmed or prior_write or not (auth_only or read_response)))
    status = details.get("http_status", getattr(exception, "http_status", None))
    status = status if type(status) is int and 100 <= status <= 599 else None
    received = submitted and (returned or confirmed or details.get("action_response_observed") is True
                              or details.get("response_observed") is True
                              or status is not None or rejected and details.get("response_observed") is not False)
    business = ("confirmed_success" if confirmed else "confirmed_failure" if submitted and rejected
                and not (auth_only or read_response)
                and not (status is not None and status >= 500) and details.get("response_observed") is not False else None)
    return action(operation, request_id, submitted=submitted, response="received" if received else None,
                  business=business, local=local)


def completed(stage=None, *, action_fact=None):
    return {"primary": None, "last_observed_stage": stage, "actions": [action_fact] if action_fact else []}


def selected_runs(run_ids):
    """批量验证固定编号的子 Run；只回传本次聚合所需的列。"""
    from core.storage.operations import common
    from core.storage.operations.diagnostic_reads import diagnostic_validity_sql, selected_diagnostic_source_cur

    ids = sorted({int(value) for value in run_ids if public_id(value)})
    if not ids:
        return {}
    with common._connect() as conn, conn.cursor() as cur:
        sources = selected_diagnostic_source_cur(cur, run_alias="r", source_systems={"team_management"})
        query = f"""SELECT r.id,r.task_id,r.status,r.execution_id,r.diagnostic_revision,
               t.parent_task_id,t.team_id,t.task_type,t.source_system,
               jsonb_build_object('parent_run_id',r.data->'parent_run_id','team_id',r.data->'team_id',
                   'invitation_id',r.data->'invitation_id','intent_fence',r.data->'intent_fence',
                   'coordinator_run_id',r.data->'coordinator_run_id','member_id',r.data#>'{{member,member_id}}') AS data,
               r.error_code,jsonb_build_object('cause_code',r.result_summary->'cause_code',
                   'error_code',r.result_summary->'error_code') AS result_summary,
               {diagnostic_validity_sql(run_alias='r', sources=sources)} AS diagnostic_check,
               r.diagnostic->'issues' AS diagnostic_issues
               FROM {common._table('operation_runs')} r JOIN {common._table('operation_tasks')} t ON t.id=r.task_id
               WHERE r.id=ANY(%s) AND t.source_system='team_management' AND r.source_system=t.source_system"""
        cur.execute(query, (ids,))
        selected = {}
        for raw in cur.fetchall():
            row = dict(raw)
            check = row.pop("diagnostic_check") or {}
            issues = row.pop("diagnostic_issues") or []
            row["diagnostic_state"] = check.get("state")
            if row["diagnostic_state"] == "ready":
                row["diagnostic"] = {"primary": check.get("primary"), "issues": issues}
            selected[int(row["id"])] = row
        return selected


def _bound_child(context, child, slot):
    data = context.run.get("data") or {}
    target = child.get("data") or {}
    if (not public_id(child.get("id")) or public_id(child["id"]) != public_id(data.get(f"{slot}_run_id"))
            or not public_id(child.get("task_id")) or public_id(child["task_id"]) != public_id(data.get(f"{slot}_task_id"))
            or public_id(child.get("parent_task_id")) != public_id(context.task_id)
            or child.get("source_system") != "team_management"):
        return False
    if slot == "identity":
        if child.get("task_type") != context.task_type or public_id(target.get("coordinator_run_id")) != public_id(context.run_id):
            return False
        return all(str(data[key]) == str(target.get(key)) for key in ("team_id", "probe_id") if data.get(key))
    if child.get("task_type") != f"team_{slot}" or public_id(target.get("parent_run_id")) != public_id(context.run_id):
        return False
    return all(data.get(key) is not None and str(data[key]) == str(target.get(key))
               for key in ("team_id", "invitation_id", "intent_fence"))


def parent_child(context, child, slot):
    if not _bound_child(context, child, slot):
        return {"primary": problem(GAP, component="diagnostics")}
    if child.get("diagnostic") and child.get("diagnostic_state") != "ready":
        try:
            selected = selected_runs([child["id"]]).get(child["id"])
            if selected:
                child = {**child, "diagnostic_state": selected["diagnostic_state"],
                         "diagnostic": selected.get("diagnostic"), "diagnostic_revision": selected.get("diagnostic_revision")}
        except Exception as exc:
            logger.warning("Team 子诊断读取失败：异常类型=%s", type(exc).__name__)
    ref = detail_reference("child_runs", context.task_id, context.run_id)
    return aggregate_observation([item_for_child(child)], detail_ref=ref, component="team")


def item_for_child(run):
    diagnostic = run.get("diagnostic") if run.get("diagnostic_state") == "ready" else None
    item = {"status": run.get("status"), "child_cause": child_cause(run)}
    if isinstance(diagnostic, Mapping):
        item["child_issues"] = [issue for issue in diagnostic.get("issues") or [] if isinstance(issue, Mapping)]
    return item


def member_observation(task_id, round_id, items, *, kind, data):
    """角色与退出沿用原逐成员胜者的具体编号和轮次。"""
    ref = detail_reference("task_results", task_id, round_id)
    try:
        selected = selected_runs(row.get("run_id") for row in items)
    except Exception as exc:
        logger.warning("Team 成员子诊断读取失败：异常类型=%s", type(exc).__name__)
        selected = {}
    values = []
    for item in items:
        run = selected.get(item.get("run_id"))
        if (run and public_id(run["task_id"]) == public_id(item["task_id"]) and run["task_type"] == kind
                and public_id(run["parent_task_id"]) == public_id(task_id)
                and public_id(run["data"].get("coordinator_run_id")) == public_id(round_id)
                and public_id(run["team_id"]) == public_id(data["team_id"])
                and public_id(run["data"].get("member_id")) == public_id(item.get("member_id"))):
            values.append(item_for_child(run))
        else:
            values.append({"status": item["status"], "error_code": None if run else item.get("error_code")})
    return aggregate_observation(values, detail_ref=ref, component="team")
