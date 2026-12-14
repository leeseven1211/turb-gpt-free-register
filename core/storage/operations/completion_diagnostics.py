"""按持久依赖和准确子 Run 读取结果，在父业务事务中登记诊断修订。"""
from collections.abc import Mapping

from core.operations.diagnostics.adapters.aggregates import (
    GAP, aggregate_observation, child_cause, detail_reference, known_code, public_id,
)
from core.storage.operations import common
from core.storage.operations.diagnostic_reads import diagnostic_validity_sql, selected_diagnostic_source_cur
from sqlalchemy import func, select
from core.storage.orm.operation_entities import DiagnosticRevision, OperationRun
from core.storage.orm.operation_runtime_entities import OperationDependency
from core.storage.orm.operation_commands import columns, first


def dependency_item_cur(cur, dependency, *, parent_run_id):
    payload = dependency.get("payload") or {}
    parent_bound = public_id(payload.get("parent_run_id"))
    summary = dependency.get("child_result") or {}
    status = dependency.get("child_status") or "unknown"
    item = {"status": status}
    if parent_bound and parent_bound != public_id(parent_run_id):
        return item
    task_id = public_id(summary.get("task_id"))
    run_id = public_id(summary.get("run_id"))
    source = dependency.get("child_source_system")
    source_id = str(dependency.get("child_source_id") or "")
    if not run_id:
        return item
    sources = selected_diagnostic_source_cur(cur, run_alias="r", source_systems={source})
    cur.execute(f"""
        SELECT r.id,r.task_id,r.status,r.execution_id,r.diagnostic_revision,r.error_code,
               r.result_summary->>'cause_code' AS stored_cause,
               r.result_summary->>'error_code' AS stored_error,
               {diagnostic_validity_sql(run_alias="r", sources=sources)} AS diagnostic_check
        FROM {common._table("operation_runs")} r JOIN {common._table("operation_tasks")} t ON t.id=r.task_id
        WHERE r.id=%s AND r.source_system=%s AND t.source_system=%s
          AND ((t.source_system IN ('webui_runtime','native_operations') AND t.id::text=%s)
               OR t.source_id=%s)
          AND (%s::bigint IS NULL OR r.task_id=%s::bigint)
        """, (int(run_id), source, source, source_id, source_id, task_id, task_id))
    row = cur.fetchone()
    if not row:
        return item
    run = dict(row)
    compatible_status = {"request_unknown", "attention_required"}
    if run["status"] != status and not ({run["status"], status} <= compatible_status):
        return item
    checked = run["diagnostic_check"]
    run["diagnostic_state"] = checked.get("state")
    run["diagnostic"] = {"primary": checked.get("primary")}
    run["result_summary"] = {"cause_code": run["stored_cause"], "error_code": run["stored_error"]}
    item["child_cause"] = child_cause(run)
    return item


def _dependency_observation(parent_run, dependency, item, ref):
    """保留固定完整计划，只替换该次依赖负责且有结果的等待步骤。"""
    payload = dependency.get("payload") or {}
    summary = parent_run.get("result_summary") or payload.get("result_summary") or {}
    finished = set(summary.get("completed_steps") or ())
    awaiting = set(summary.get("awaiting_steps") or ())
    blocked = {value.get("step"): value for value in summary.get("blocked") or () if isinstance(value, Mapping)}
    required = dict.fromkeys(summary.get("required_steps") or summary.get("planned_steps") or (
        [*summary.get("completed_steps", ()), *blocked, *summary.get("pending_steps", ()), *sorted(awaiting)]))
    continuation = set(summary.get("continuation_steps") or payload.get("remaining_steps") or ())
    child_result = dependency.get("child_result") or {}
    step_results = child_result.get("step_results")
    step_results = dict(step_results) if isinstance(step_results, Mapping) else {}
    for saved in child_result.get("setup_step_results") or ():
        if isinstance(saved, Mapping) and isinstance(saved.get("result"), Mapping):
            step_results.setdefault(saved.get("step"), saved["result"])
    rows = []
    for step in required:
        if step in finished:
            row = {"status": "success"}
        elif step in blocked:
            row = {"status": "blocked", "reason_code": known_code(blocked[step].get("reason_code"),
                    "token_missing" if step == "refresh_at" else GAP)}
        elif step in awaiting:
            row = dict(item)
        elif "account_setup" in awaiting and step in {"password", "twofa", "plan_check"} and step not in continuation:
            # 一个配置子任务可覆盖多步；未逐步留证时不能把总失败复制到每一步。
            result = step_results.get(step) if item.get("child_cause") else None
            if isinstance(result, Mapping):
                status = result.get("status") or ("success" if result.get("ok") is True else "pending")
                row = {**item, "status": "pending" if status == "not_executed" else status}
            else:
                row = {"status": "pending"}
        else:
            row = {"status": "pending"}
        rows.append(row)
    observed = aggregate_observation(rows, detail_ref=ref, component="account")
    child_observed = aggregate_observation([item], detail_ref=ref, component="account")
    previous = parent_run.get("diagnostic") or {}
    for key in ("actions", "last_success", "last_observed_stage"):
        if previous.get(key) is not None:
            observed[key] = previous[key]
    # 子失败仍可解释等待受阻；计数只描述原计划，不额外虚构一个计划项。
    for source in (child_observed, previous):
        primary = source.get("primary")
        if primary and primary != observed.get("primary"):
            if observed.get("primary") is None:
                observed["primary"] = primary
            else:
                observed["issues"].append(primary)
        observed["issues"].extend(source.get("issues") or ())
        observed["related_causes"].extend(source.get("related_causes") or ())
    return observed


def write_dependency_diagnostic_cur(cur, *, dependency_id, parent, parent_run):
    from core.storage.operations.diagnostic_revisions import apply_diagnostic_correction_cur, prepare_diagnostic_proposal_cur

    dep = first(cur.connection, select(*columns(OperationDependency)).where(
        OperationDependency.id == int(dependency_id), OperationDependency.dependency_type == "account_completion",
        OperationDependency.parent_source_system == "webui_runtime", OperationDependency.parent_source_id == str(parent["id"]),
    ))
    if not dep:
        return
    if (dep["payload"] or {}).get("parent_run_id") and str(dep["payload"]["parent_run_id"]) != str(parent_run["id"]):
        return
    if not (dep["payload"] or {}).get("parent_run_id"):
        count = first(cur.connection, select(func.count().label("n")).where(OperationRun.task_id == parent["id"]))
        if count["n"] != 1:
            return
    item = dependency_item_cur(cur, dep, parent_run_id=parent_run["id"])
    cause = item.get("child_cause") or {}
    context = {"dependency_id": dependency_id}
    if cause:
        context.update(child_task_id=cause["task_id"], child_run_id=cause["run_id"])
    key = f"completion.dependency:{parent_run['id']}:{dependency_id}:{cause.get('run_id') or 'missing'}"
    # 相同业务回执重放时已持父 Run 锁；不能用更新后的版本重新生成同一清单。
    if first(cur.connection, select(DiagnosticRevision.id).where(
        DiagnosticRevision.run_id == parent_run["id"], DiagnosticRevision.change_key == key,
    )):
        return
    ref = detail_reference("child_runs", parent["id"], parent_run["id"])
    observed = _dependency_observation(parent_run, dep, item, ref)
    proposal = prepare_diagnostic_proposal_cur(cur, run_id=parent_run["id"], observation=observed,
        rule_id="dependency_result", reason="已领取的补全依赖写回该次父执行的子任务结果", rule_context=context)
    apply_diagnostic_correction_cur(cur, proposal=proposal, change_key=key)


def legacy_dependency_observation(dependency):
    """旧父任务只取持久化子回执，不从逻辑 Task 的最新 Run 补齐。"""
    item = {"status": dependency.get("child_status") or "unknown"}
    if public_id((dependency.get("child_result") or {}).get("run_id")):
        with common._connect() as conn, conn.cursor() as cur:
            item = dependency_item_cur(cur, dependency, parent_run_id=None)
    return aggregate_observation([item], detail_ref=None, component="account")
