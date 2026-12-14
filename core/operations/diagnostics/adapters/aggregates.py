"""按当前固定明细聚合批量与父子任务的诊断成果。"""

from collections import Counter, defaultdict
from collections.abc import Mapping

from ..catalog import REASONS, REASON_ALIASES, get_reason
from ..legacy import identifier, issue_from_code

GAP = "task_failure_diagnostics_missing"
_BUCKETS = {
    "success": "succeeded", "updated": "succeeded", "failed": "failed", "deactivated": "failed",
    "interrupted": "failed", "unsupported": "blocked", "partial_success": "partial",
    "cancelled": "cancelled", "stopped": "cancelled", "skipped": "skipped",
    "request_unknown": "unconfirmed", "attention_required": "unconfirmed", "blocked": "blocked",
    "none": "pending", "waiting": "pending", "running": "pending", "queued": "pending",
    "pending": "pending", "cancelling": "pending", "stopping": "pending", "settling": "pending",
}
_GROUP_LIMIT = 20
_SAMPLE_LIMIT = 5


def public_id(value):
    if type(value) not in (int, str):
        return None
    text = str(value)
    if not text.isascii() or not text.isdigit() or not 1 <= len(text) <= 19:
        return None
    numeric = int(text)
    return text if 0 < numeric < 2**63 and str(numeric) == text else None


def known_code(*values):
    for value in values:
        if isinstance(value, str) and (value in REASONS or value in REASON_ALIASES):
            return get_reason(value).reason_code
    return GAP


def detail_reference(kind, task_id, run_id, **identity):
    values = {key: public_id(value) for key, value in dict(task_id=task_id, run_id=run_id, **identity).items()}
    return {"kind": kind, **values} if all(values.values()) else None


def child_cause(run):
    """调用方先核对父子关系；规范观察只采信已通过有效性校验的这一 Run。"""
    task_id, run_id = public_id(run.get("task_id")), public_id(run.get("id"))
    if not task_id or not run_id:
        return None
    primary = (run.get("diagnostic") or {}).get("primary") or {}
    if run.get("diagnostic_state") != "ready":
        primary = {}
    summary = run.get("result_summary") or {}
    code = known_code(primary.get("reason_code")) if primary else known_code(
        summary.get("cause_code"), summary.get("error_code"), run.get("error_code"))
    ref = {"kind": "run_result", "task_id": task_id, "run_id": run_id}
    execution_id = identifier(run.get("execution_id"))
    if execution_id:
        ref["execution_id"] = execution_id
    return {"relation": "child", "task_id": task_id, "run_id": run_id, "execution_id": execution_id,
            "reason_code": code, "resolution": primary.get("resolution") or get_reason(code).specificity,
            "evidence_ref": ref,
            **({"diagnostic_revision": run["diagnostic_revision"]} if run.get("diagnostic_state") == "ready" and
               type(run.get("diagnostic_revision")) is int and run["diagnostic_revision"] > 0 else {})}


def problem(code, *, component, stage=None, operation=None, fields=None):
    location = {"stage": stage, "step_id": stage, "operation": operation} if stage else None
    return issue_from_code(code, source="structured", authored={"component": component},
                           location=location, refs=[{"kind": "run_result"}], fields=fields)


def _outcome(counts):
    total = counts["total"]
    if not total:
        return "empty"
    for bucket, outcome in (("failed", "all_failed"), ("succeeded", "all_succeeded"), ("pending", "waiting"),
                            ("skipped", "all_skipped"), ("unconfirmed", "unconfirmed"), ("blocked", "blocked"),
                            ("cancelled", "cancelled")):
        if counts[bucket] == total:
            return outcome
    return "partial_success" if counts["succeeded"] or counts["partial"] else "mixed"


def aggregate_observation(items, *, detail_ref, component, stage=None):
    """只保留有界样本，失败组按全部明细计数；分页明细承载完整业务对象。"""
    counts = Counter(total=0, succeeded=0, failed=0, pending=0)
    failed = Counter()
    samples = defaultdict(list)
    related = {}
    problems = {}
    for offset, item in enumerate(items):
        bucket = _BUCKETS.get(item.get("status"), "unconfirmed")
        counts["total"] += 1
        counts[bucket] += 1
        for issue in item.get("child_issues") or ():
            child_code = known_code(issue.get("reason_code"))
            if child_code not in problems and len(problems) < _GROUP_LIMIT:
                problems[child_code] = problem(child_code, component=component)
            child_ref = item.get("child_cause")
            if child_ref and child_code not in related and len(related) < _GROUP_LIMIT:
                related[child_code] = {**child_ref, "reason_code": child_code,
                                       "resolution": issue.get("resolution") or get_reason(child_code).specificity}
        if bucket in {"pending", "succeeded"}:
            continue
        cause = item.get("child_cause") or {}
        code = known_code(cause.get("reason_code"), item.get("reason_code"), item.get("error_code"))
        if cause and code not in related and len(related) < _GROUP_LIMIT:
            related[code] = cause
        if code not in problems and len(problems) < _GROUP_LIMIT:
            data = item.get("data")
            fields = {"exception_type": data.get("exception_type")} if isinstance(data, Mapping) else {}
            if code == GAP:
                fields["upstream_code"] = identifier(item.get("reason_code") or item.get("error_code"))
            problems[code] = problem(code, component=component, fields=fields)
        if bucket == "failed":
            failed[code] += 1
            if len(samples[code]) < _SAMPLE_LIMIT:
                ref = cause.get("evidence_ref")
                if ref is None and detail_ref:
                    ref = {"kind": "run_result", "task_id": detail_ref["task_id"], "run_id": detail_ref["run_id"],
                           "summary": f"明细第 {offset + 1} 项"}
                if ref:
                    samples[code].append(ref)
    ranked = sorted(failed, key=lambda code: (-failed[code], code))
    retained = ranked[:_GROUP_LIMIT]
    outcome = _outcome(counts)
    primary = None
    if len(ranked) == 1:
        primary = problems.get(ranked[0]) or problem(ranked[0], component=component)
    elif ranked:
        primary = problem("aggregate_item_failures", component=component)
    elif (counts["partial"] or counts["unconfirmed"]) and len(problems) == 1:
        primary = next(iter(problems.values()))
    return {
        "primary": primary, "issues": [issue for issue in problems.values() if issue != primary],
        "last_observed_stage": stage, "related_causes": list(related.values()),
        "aggregate": {"observed_outcome": outcome, "counts": dict(counts),
                      "reason_groups": [{"reason_code": code, "count": failed[code], "samples": samples[code]}
                                        for code in retained],
                      "omitted_group_count": len(ranked) - len(retained),
                      "omitted_failed_count": sum(failed[code] for code in ranked[_GROUP_LIMIT:]),
                      "detail_ref": detail_ref},
    }


def parent_status_observation(children):
    """只有逻辑父关系时，按此次子状态结算，不关联子任务的历史执行事实。"""
    codes = {"deactivated": "account.deactivated", "cancelled": "user.interrupted"}
    items = ({"status": child["status"], "reason_code": codes.get(child["status"])} for child in children)
    return aggregate_observation(items, detail_ref=None, component="runtime")


def command_observation(context, command_id, items, *, stage):
    ref = detail_reference("bulk_items", getattr(context, "task_id", None), context.run_id, command_id=command_id)
    return aggregate_observation(items, detail_ref=ref, component="runtime", stage=stage)


def completion_observation(summary, *, status, setup=None, cause=None, exception=None):
    """按原计划的完整要求统计一次，不重复累计续接或沿用上一代异常。"""
    required = dict.fromkeys(summary.get("required_steps") or summary.get("planned_steps") or ())
    finished = set(summary.get("completed_steps") or ())
    blocked = {item.get("step"): item for item in summary.get("blocked") or () if isinstance(item, Mapping)}
    rows = []
    for step in required:
        if step in blocked:
            code = known_code(blocked[step].get("reason_code"), "token_missing" if step == "refresh_at" else GAP)
            rows.append({"status": "blocked", "reason_code": code})
        else:
            rows.append({"status": "success" if step in finished else "pending"})
    result = aggregate_observation(rows, detail_ref=None, component="account")
    if setup:
        for key in ("primary", "actions", "related_causes", "last_success", "last_observed_stage"):
            if setup.get(key) is not None:
                result[key] = setup[key]
        result["issues"] = [*setup.get("issues", ()), *result.get("issues", ())]
    if cause or (status in {"failed", "attention_required", "deactivated", "unsupported", "cancelled"}
                 and not result.get("primary")):
        code = known_code(cause, {"deactivated": "account.deactivated", "cancelled": "user.interrupted"}.get(status))
        result["primary"] = problem(code, component="account",
                                    fields={"exception_type": type(exception).__name__} if exception else None)
    return result


def historical_observation(run, evidence):
    """只从已有完整的结算计数和原因组重建摘要，不查最新子执行。"""
    task_type = run.get("task_type")
    summary = run.get("result_summary")
    if task_type not in {"bulk_mutation", "bulk_terminate", "task_terminate_bulk", "team_member_roles",
                         "team_member_leave", "team_member_remove", "team_join_request"} or not isinstance(summary, Mapping):
        return None
    groups = summary.get("reason_groups")
    if not isinstance(groups, list):
        return None
    is_command = task_type in {"bulk_mutation", "bulk_terminate", "task_terminate_bulk"}
    fields = {"succeeded": "updated_count" if is_command else "success_count", "failed": "failed_count"}
    if is_command or task_type == "team_join_request":
        fields["skipped"] = "skipped_count"
    if task_type in {"team_member_leave", "team_member_remove"}:
        fields["partial"] = "partial_count"
    if task_type == "team_join_request":
        fields["pending"] = "pending_count"
    counts = Counter({bucket: summary.get(key) for bucket, key in fields.items()})
    if any(type(n) is not int or not 0 <= n < 2**63 for n in counts.values()):
        return None
    total = sum(counts.values())
    if is_command:
        requested, duplicates = summary.get("requested_count"), summary.get("duplicate_count")
        if type(requested) is not int or type(duplicates) is not int or duplicates < 0 or requested - duplicates != total:
            return None
    elif type(summary.get("unique_count")) is not int or summary["unique_count"] != total:
        return None
    frequencies = Counter()
    for row in groups:
        if not isinstance(row, Mapping):
            return None
        code = identifier(row.get("reason_code"))
        count = row.get("count")
        if not code or type(count) is not int or not 1 <= count < 2**63:
            return None
        frequencies[get_reason(code).reason_code] += count
    if sum(frequencies.values()) != counts["failed"]:
        return None
    counts["total"] = total
    ranked = sorted(frequencies, key=lambda code: (-frequencies[code], code))
    detail = None
    if is_command:
        detail = detail_reference("bulk_items", run.get("task_id"), run.get("run_id") or run.get("id"),
                                  command_id=summary.get("command_id"))
    elif task_type == "team_join_request":
        detail = detail_reference("child_runs", run.get("task_id"), run.get("run_id") or run.get("id"),
                                  team_id=summary.get("team_id"), join_request_id=summary.get("join_request_id"))
    elif summary.get("item_pages"):
        detail = detail_reference("task_results", run.get("task_id"), run.get("run_id") or run.get("id"))
    return {"origin": "legacy_adapter", "aggregate": {"observed_outcome": _outcome(counts), "counts": dict(counts),
            "reason_groups": [{"reason_code": code, "count": frequencies[code], "samples": []}
                              for code in ranked[:_GROUP_LIMIT]],
            "omitted_group_count": max(0, len(ranked) - _GROUP_LIMIT),
            "omitted_failed_count": sum(frequencies[code] for code in ranked[_GROUP_LIMIT:]), "detail_ref": detail}}
