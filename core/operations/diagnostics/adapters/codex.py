"""Codex 与同步诊断适配器的公共入口、巡检聚合与历史迁移。"""
from collections import Counter
from contextvars import ContextVar

from ..catalog import get_reason
from ..legacy import identifier, issue_from_code, mapping
from .codex_facts import (
    action, issue, local_action, observation, readback_action, refresh_observation,
    sub2api_facts, sub2api_operation, sub2api_result,
)
from .codex_oauth import (
    OAuthObservation, current_oauth, oauth_attempt, oauth_fact, oauth_failure, oauth_phase, observe_oauth,
)
from .scan_subjects import ScanSubjects


def _public_id(value):
    if type(value) is int:
        return str(value) if 0 < value <= 2**63 - 1 else None
    if type(value) is str and 0 < len(value) <= 19 and value.isascii() and value.isdigit() and not value.startswith("0"):
        return value if int(value) <= 2**63 - 1 else None
    return None


def child_cause(code, *, run_id, task_id=None, execution_id=None, revision=None):
    run_id = _public_id(run_id)
    if run_id is None:
        return None
    reason = get_reason(identifier(code) or "task_failure_diagnostics_missing")
    task_id, execution_id = _public_id(task_id), identifier(execution_id)
    return {"relation": "child", "task_id": task_id, "run_id": run_id, "execution_id": execution_id,
            **({"diagnostic_revision": revision} if type(revision) is int and revision > 0 else {}),
            "reason_code": reason.reason_code, "resolution": reason.specificity,
            "evidence_ref": {"kind": "run_result", "task_id": task_id, "run_id": run_id,
                             "execution_id": execution_id}}


class ScanObservation:
    """只在真实扫描 Run 上收集有界样本，原统计由巡检入口维护。"""

    def __init__(self, provider):
        self.provider = provider
        self.related = {}
        self.problems = {}
        self.scan_action = None
        self.in_repair = False
        self.subjects = ScanSubjects()

    def account(self, code, *, account_id, remote_ids):
        if self.subjects.add(code, account_id=account_id, remote_ids=remote_ids):
            self.record(code, stage=f"{self.provider}_repair")

    def scan_response(self, *, confirmed, exception=None):
        http_status = getattr(exception, "diagnostic_http_status", None)
        received = confirmed is True or type(http_status) is int
        self.scan_action = action(
            f"{self.provider}_scan", submission="submitted" if received else "unobserved",
            response="received" if received else "unobserved",
            business="confirmed_success" if confirmed else "unconfirmed",
            local="not_applicable",
        )

    def child(self, code, *, run_id, task_id=None, execution_id=None, revision=None):
        if len(self.related) >= 20:
            return
        if relation := child_cause(code, run_id=run_id, task_id=task_id, execution_id=execution_id, revision=revision):
            self.related[(relation["run_id"], relation["reason_code"])] = relation

    def record(self, code, *, stage=None, exception=None):
        normalized = identifier(code) or "task_failure_diagnostics_missing"
        if len(self.problems) < 20:
            self.problems.setdefault(normalized, self.problem(normalized, stage=stage, exception=exception))

    def alias_problem(self, aggregate_code, code, *, stage=None, exception=None):
        self.problems[aggregate_code] = self.problem(code, stage=stage, exception=exception)

    def child_run(self, run, fallback, *, run_id, task_id=None, account_id=None):
        actual_run = _public_id(run.get("id"))
        actual_task = _public_id(run.get("task_id"))
        actual_account = _public_id(run.get("account_id"))
        if actual_run is None or actual_run != _public_id(run_id):
            return
        if actual_task and _public_id(task_id) not in (None, actual_task):
            return
        if actual_account and _public_id(account_id) not in (None, actual_account):
            return
        summary = mapping(run.get("result_summary"))
        diagnostic = mapping(run.get("diagnostic"))
        scope = mapping(diagnostic.get("scope"))
        basis = mapping(diagnostic.get("basis"))
        code, revision = None, None
        if (
            run.get("diagnostic_state") == "ready" and _public_id(scope.get("run_id")) == actual_run
            and _public_id(scope.get("task_id")) == actual_task
            and scope.get("execution_id") == run.get("execution_id")
            and basis.get("terminal_status") == run.get("status")
        ):
            code = identifier(mapping(diagnostic.get("primary")).get("reason_code"))
            if code:
                revision = run.get("diagnostic_revision")
        code = code or next((value for item in (summary.get("cause_code"), summary.get("error_code"), run.get("error_code"))
                             if (value := identifier(item))), fallback)
        self.child(code, run_id=actual_run, task_id=actual_task or task_id, execution_id=run.get("execution_id"),
                   revision=revision)

    def problem(self, code, *, stage=None, exception=None):
        step = f"{self.provider}_scan"
        stage = identifier(stage) or step
        operation = f"{self.provider}_repair_submit" if stage in {
            "refresh_selection", "refresh_batch", "sync_submit", "reauth_submit", "sub2api_repair", "c2a_repair",
        } else step
        return issue(code, stage, operation, self.provider, exception=exception, step=step)

    def finish(self, result, *, failed=False, failure_code=None, stage=None):
        reasons = result.get("reasons") or {}
        if not isinstance(reasons, dict):
            reasons = {reason["code"]: reason["count"] for reason in reasons}
        counts = Counter()
        for code, count in reasons.items():
            if type(count) is int and count > 0:
                distinct = mapping(self.problems.get(code)).get("reason_code") or code
                counts[get_reason(identifier(distinct) or "task_failure_diagnostics_missing").reason_code] += count
        groups = []
        for code, count in counts.most_common(20):
            samples = self.subjects.for_reason(code) + [
                ref["evidence_ref"] for ref in self.related.values() if ref["reason_code"] == code]
            groups.append({"reason_code": code, "count": count, "samples": samples[:5]})
        primary = None
        if failed:
            primary = self.problems.get(failure_code) or self.problem(failure_code, stage=stage)
        problems = [problem for problem in self.problems.values() if problem != primary]
        actions = [self.scan_action] if self.scan_action else []
        repair_submissions = sum(value for name in ("refresh_queued", "reauth_queued", "sync_queued")
                                 if type(value := result.get(name)) is int and value > 0)
        if repair_submissions:
            actions.append(action(f"{self.provider}_repair_submit", response="not_applicable",
                                  business="confirmed_success", local="saved"))
        return observation(primary=primary, issues=problems, actions=actions, related=self.related.values(), stage=stage,
                           aggregate={"reason_groups": groups})


current_scan = ContextVar("codex_sync_diagnostic_scan", default=None)


_HISTORICAL_CHILD_FAILURES = {"failed", "attention_required", "request_unknown", "deactivated",
                              "interrupted", "cancelled", "canceled", "stopped", "terminated"}


def _historical_identity(record, run):
    return all(
        record.get(field) is None or str(record[field]) == str(run.get(field))
        for field in ("task_id", "run_id", "run_uuid", "execution_id", "attempt_id")
    )


def _historical_request(run, summary, key):
    from ..normalize import _merge_identity

    request = mapping(summary.get(key))
    if not request:
        return None, None
    request_scope = mapping(request.get("scope"))
    summary_scope = mapping(summary.get("scope"))
    if any(record.get("relation") not in (None, "current")
           for record in (summary, summary_scope, request, request_scope)):
        return None, None
    request_identity = _merge_identity(request, request_scope)
    if request_identity is None or not _historical_identity(request_identity, run):
        return None, None
    if _merge_identity(run, mapping(run.get("scope")), summary, summary_scope, request_identity) is None:
        return None, None
    return request, request_identity


def _historical_scan(run, summary, evidence):
    from ..normalize import _event_state

    observer = ScanObservation(run["task_type"].removesuffix("_scan"))
    child_tasks = summary.get("child_tasks")
    for item in child_tasks if isinstance(child_tasks, list) else ():
        child = mapping(item)
        if (identifier(child.get("status")) in _HISTORICAL_CHILD_FAILURES
                and _public_id(child.get("run_id")) != _public_id(run.get("run_id"))):
            code = identifier(child.get("reason_code") or child.get("error_code"))
            if code:
                observer.child(code, run_id=child.get("run_id"), task_id=child.get("task_id"),
                               execution_id=child.get("execution_id"))
    for event in evidence:
        detail = mapping(event.get("detail"))
        if (
            str(event.get("run_id") or "") != str(run.get("run_id") or "")
            or not _historical_identity(event, run) or not _historical_identity(detail, run)
            or not _historical_identity(mapping(detail.get("scope")), run)
            or detail.get("relation") != "child"
            or _event_state(identifier(event.get("event_type")) or "", detail) == "failed"
        ):
            continue
        code = identifier(detail.get("reason_code") or detail.get("cause_code") or detail.get("error_code"))
        if code and _public_id(detail.get("child_run_id")) != _public_id(run.get("run_id")):
            observer.child(code, task_id=detail.get("child_task_id"), run_id=detail.get("child_run_id"),
                           execution_id=detail.get("child_execution_id"))
    raw_counts = summary.get("reasons")
    if isinstance(raw_counts, list):
        raw_counts = {code: item.get("count") for item in map(mapping, raw_counts)
                      if (code := identifier(item.get("code")))}
    elif not isinstance(raw_counts, dict):
        raw_counts = {}
    result = observer.finish({**summary, "reasons": raw_counts})
    return result if result["related_causes"] or result["aggregate"]["reason_groups"] else None


def historical_observation(run, evidence):
    """补充旧 Run 独立动作和已关联的修复结果，通用原因由原规范化处理。"""
    run = {**run, "run_id": run.get("run_id") or run.get("id")}
    summary = mapping(run.get("result_summary"))
    if not _historical_identity(summary, run) or not _historical_identity(mapping(summary.get("scope")), run):
        return None
    task_type, status = run.get("task_type"), run.get("status")
    if task_type in {"c2a_scan", "sub2api_scan"}:
        return _historical_scan(run, summary, evidence)
    if task_type == "codex_retry":
        # 旧凭证名可能包含账号身份，只采用明确保存标记。
        oauth = {key: summary[key] for key in (
            "ok", "credential_confirmed", "callback_submitted", "cause_code", "error_code",
            "account_unusable_error_code", "remote_write_rejected",
        ) if key in summary}
        oauth["auth_diagnostics"], auth_identity = _historical_request(run, summary, "auth_diagnostics")
        sync, sync_identity = _historical_request(run, summary, "sub2api_sync")
        result = OAuthObservation().finish(
            oauth, status=status, summary={"sub2api_sync": sync}, auth_identity=auth_identity,
            sync_identity=sync_identity, from_saved_summary=True,
        )
        if summary.get("credential_saved") is True and not any(
            item["operation"] == "codex_credential_save" for item in result["actions"]
        ):
            result["actions"].append(local_action("codex_credential_save", True))
        reason = mapping(result["primary"]).get("reason_code", "")
        if not (reason.startswith("codex_phone_") and summary.get("cause_code") == "codex_phone_verification_failed"):
            result["primary"] = None
    elif task_type == "codex_token_refresh":
        if not any(key in summary for key in (
            "action_dispatched", "remote_request_started", "remote_response_received", "credential_persisted", "sub2_sync",
        )):
            return None
        sync = {"status": summary.get("sub2_sync"), "reason_code": summary.get("sub2_sync_reason_code")}
        result = refresh_observation({**summary, "status": status}, sync=sync)
        result["primary"] = None
        if summary.get("credential_persisted") is True:
            request_id = identifier(summary.get("remote_request_id"))
            result["actions"].append(local_action("codex_credential_save", True, request_id=request_id))
            if status == "success" and summary.get("checkpoint") == "credential_persisted":
                result["actions"].append(readback_action("codex_credential_readback", True, request_id=request_id))
    elif task_type == "c2a_session_reimport":
        existing = identifier(summary.get("action")) in {"already_synced", "remote_at_newer"}
        created = summary.get("created") is True or summary.get("remote_import_confirmed") is True
        updated = summary.get("updated") is True or (
            summary.get("remote_update_confirmed") is True and summary.get("action") == "update"
        )
        facts = []
        for confirmed, operation in ((created, "c2a_create_account"), (updated, "c2a_update_access_token"),
                                     (existing, "c2a_resolve")):
            if confirmed:
                facts.append(action(operation, submission="submitted", response="received",
                                    business="confirmed_success"))
        if existing:
            facts.append(action("c2a_update_access_token", submission="not_submitted",
                                response="not_applicable", business="not_applicable", local="not_attempted"))
        if (created or updated) and summary.get("error_code") == "c2a_local_receipt_writeback_failed":
            facts.append(local_action("c2a_receipt_writeback", False))
        result = observation(actions=facts)
    elif task_type == "sub2api_manual_upload" and summary.get("uploaded") is True:
        # 旧 local_writeback 同时覆盖业务保存、读回与终态回执，无法判定哪个动作失败。
        local = True if status == "success" else None
        result = sub2api_result({"uploaded": True, "local_confirmation": local}, upload_operation=task_type)
    elif task_type == "sub2api_sync" and status == "success" and type(summary.get("synced")) is bool:
        result = sub2api_result({
            "uploaded": True, "enabled": True, "local_confirmation": summary["synced"],
            **({"stage": "persist_metadata", "error_code": "sub2api_local_confirmation_conflict"}
               if not summary["synced"] else {}),
        })
    else:
        return None
    result.pop("last_observed_stage", None)
    for problem in (result["primary"], *result["issues"]):
        if problem:
            problem["evidence"]["source"] = "legacy_code"
    return result if result["primary"] or result["issues"] or result["actions"] else None
