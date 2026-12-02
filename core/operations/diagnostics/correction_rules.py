"""有直接证据的历史诊断更正规则，不修改业务事实。"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy

from core.operations.stages import normalize_step_state

from .catalog import get_reason
from .legacy import mapping
from .normalize import normalize_diagnostic

_PENDING = "twofa_prior_activation_unconfirmed"
_PENDING_MESSAGE = "原 Authenticator 激活结果尚未确认，已保留原密钥"
_SETUP_TYPES = frozenset({"twofa_setup", "twofa_change", "twofa_retry", "account_setup_retry", "account_completion"})
_FAILED = frozenset({"failed", "partial_success", "attention_required", "request_unknown", "unknown", "unconfirmed"})
_IDENTITIES = ("task_id", "run_id", "run_uuid", "execution_id", "attempt_id")
_SECONDARY_RELATIONS = frozenset({"historical", "child", "cleanup", "recovered"})
_PENDING_ACTION = {"submission": "not_submitted", "response": "not_applicable",
    "business_result": "not_applicable", "local_result": "not_attempted"}


def _context(run: Mapping) -> dict:
    return {**run, "run_id": run.get("id") or run.get("run_id")}


def _same_identity(record: Mapping, context: Mapping) -> bool:
    for declared in (record, mapping(record.get("scope"))):
        for key in _IDENTITIES:
            if declared.get(key) is not None and str(declared[key]) != str(context.get(key)):
                return False
    return True


def _current_record(record: Mapping, context: Mapping) -> bool:
    if not _same_identity(record, context):
        return False
    for declared in (record, mapping(record.get("scope"))):
        if declared.get("relation") in _SECONDARY_RELATIONS:
            return False
        if any(declared.get(key) is not None for key in ("child_task_id", "child_run_id", "child_execution_id")):
            return False
    return True


def _current_event(event: Mapping, context: Mapping) -> bool:
    detail = mapping(event.get("detail"))
    if event.get("run_id") is None or str(event["run_id"]) != str(context.get("run_id")):
        return False
    return all(_current_record(record, context) for record in (event, detail))


def _event_state(event: Mapping) -> str | None:
    detail = mapping(event.get("detail"))
    event_type = str(event.get("event_type") or "")
    typed = normalize_step_state(event_type.removeprefix("stage.")) if event_type.startswith("stage.") else None
    stated = normalize_step_state(detail.get("step_state") or detail.get("state_after"))
    if typed and stated and typed != stated:
        return None
    if typed:
        return typed
    if event_type == "request.failed" or (event_type == "remote.receipt_received" and detail.get("outcome") == "rejected"):
        return "failed"
    if event_type in {"legacy.progress", "diagnostic.observation"} or event_type.startswith("run."):
        return None
    return stated


def _result_ref(context: Mapping) -> dict:
    return {"kind": "run_result", **{key: str(context[key]) for key in _IDENTITIES if context.get(key) is not None}}


def _pending_record(record: Mapping, context: Mapping) -> bool:
    if not _current_record(record, context) or record.get("mutation_submitted") is not False:
        return False
    if record.get("status") not in (None, *_FAILED) or record.get("ok") is True:
        return False
    if record.get("remote_receipt_state") not in (None, "unknown", "not_submitted"):
        return False
    codes = {record.get(key) for key in ("reason_code", "cause_code", "error_code") if isinstance(record.get(key), str)}
    message = str(record.get("message") or record.get("error_message") or "").strip()
    return _PENDING in codes or message == _PENDING_MESSAGE


def _success_reference(ref: Mapping, context: Mapping, events: list[Mapping]) -> bool:
    if ref.get("kind") != "event" or not _same_identity(ref, context):
        return False
    keys = [key for key in ("event_id", "event_uuid") if ref.get(key)]
    if not keys:
        return False
    matches = [event for event in events if all(
        str(event.get("id" if key == "event_id" else key)) == str(ref[key]) for key in keys)]
    return len(matches) == 1 and _event_state(matches[0]) == "success"


def _only_success_evidence(primary: Mapping, context: Mapping, events: list[Mapping]) -> bool:
    refs = list(mapping(primary.get("evidence")).get("refs") or [])
    location_ref = mapping(mapping(primary.get("location")).get("evidence_ref"))
    if location_ref:
        refs.append(location_ref)
    return bool(refs) and all(_success_reference(ref, context, events) for ref in refs)


def _pending_proposal(run: Mapping, context: Mapping, events: list[Mapping]) -> dict | None:
    if context.get("task_type") not in _SETUP_TYPES:
        return None
    summary = mapping(run.get("result_summary"))
    if not _current_record(summary, context):
        return None
    existing = mapping(run.get("diagnostic"))
    primary = mapping(existing.get("primary"))
    current_ready = (mapping(run.get("diagnostic_check")).get("state") == "ready"
        and _same_identity(mapping(existing.get("scope")), context))
    if current_ready:
        if (primary.get("resolution") == "identified" and primary.get("reason_code") != _PENDING
                and not _only_success_evidence(primary, context, events)):
            return None
        # 原因缺口不等于动作事实缺失；旧结果不能否定已确认的任一独立维度。
        for fact in existing.get("actions") or []:
            if fact.get("operation") == "mfa_activate" and any(
                    fact.get(axis) not in (None, "unobserved", "unconfirmed", expected)
                    for axis, expected in _PENDING_ACTION.items()):
                return None
    direct = {**summary}
    if not direct.get("message") and not direct.get("error_message"):
        direct["error_message"] = run.get("error_message")
    nested = mapping(mapping(summary.get("step_results")).get("twofa"))
    for parent in (run, summary, mapping(summary.get("error_info"))):
        for key in ("cause_code", "error_code", "reason_code", "code"):
            code = parent.get(key)
            if isinstance(code, str) and code != _PENDING and get_reason(code).specificity == "identified":
                return None
    direct_pending = any(_pending_record(record, context) for record in (run, direct))
    if not direct_pending:
        if not _pending_record(nested, context):
            return None
        # 仅步骤明细命中时，不替多个失败步骤擅自选择终态主因。
        steps = mapping(summary.get("step_results"))
        if any(mapping(steps.get(key)).get("status") in _FAILED or mapping(steps.get(key)).get("ok") is False
               for key in ("password", "plan_check")):
            return None
    # 不以一条旧候选覆盖同次执行中已有的另一失败请求。
    if any(_event_state(event) == "failed" for event in events):
        return None
    ref = _result_ref(context)
    observation = {
        "origin": "correction",
        "primary": {"reason_code": _PENDING, "kind": "blocked", "component": "openai_auth",
            "location": {"step_id": "set_twofa", "stage": "twofa", "operation": "twofa_candidate_check", "evidence_ref": ref},
            "evidence": {"source": "historical_result_correction", "refs": [ref]}},
        "actions": [{"operation": "mfa_activate", **_PENDING_ACTION, "evidence_ref": ref}],
        "related_causes": [{"relation": "historical", "task_id": None, "run_id": None,
            "execution_id": None, "reason_code": _PENDING, "resolution": "coarse", "evidence_ref": ref}],
    }
    location = mapping(primary.get("location"))
    facts = [fact for fact in existing.get("actions") or [] if fact.get("operation") == "mfa_activate"]
    if (current_ready
            and primary.get("reason_code") == _PENDING and primary.get("resolution") == "identified"
            and location.get("step_id") == "set_twofa" and location.get("operation") == "twofa_candidate_check"
            and len(facts) == 1 and all(facts[0].get(key) == value for key, value in _PENDING_ACTION.items())):
        return None
    if existing:
        observation["last_success"] = deepcopy(existing.get("last_success"))
        observation["last_observed_stage"] = existing.get("last_observed_stage")
        observation["issues"] = deepcopy(existing.get("issues") or [])
        observation["aggregate"] = deepcopy(existing.get("aggregate"))
        observation["actions"] = [*deepcopy([fact for fact in existing.get("actions") or []
            if fact.get("operation") != "mfa_activate"]), *observation["actions"]]
        observation["related_causes"] = [*deepcopy([cause for cause in existing.get("related_causes") or []
            if not (cause.get("relation") == "historical" and cause.get("reason_code") == _PENDING)]),
            *observation["related_causes"]]
    observation = normalize_diagnostic(context=context, observation=observation, evidence=events, legacy=run)
    return {"kind": "certain", "rule_id": _PENDING, "rule_version": 1,
        "reason": "旧结果明确记录原激活未确认且本次未提交新配置", "diagnostic": observation}


def _failure_reference(run: Mapping) -> Mapping:
    existing = mapping(run.get("diagnostic"))
    primary = mapping(existing.get("primary"))
    ref = mapping(mapping(primary.get("location")).get("evidence_ref"))
    if ref.get("kind") == "event" and (ref.get("event_id") or ref.get("event_uuid")):
        return ref
    # 已有规范诊断没有事件失败位置时，旧兼容指针不能重新取得原因决定权。
    if existing:
        return {}
    summary, data = mapping(run.get("result_summary")), mapping(run.get("data"))
    event_id = run.get("failure_event_id") or summary.get("failure_event_id") or data.get("failure_event_id")
    return {"kind": "event", "event_id": str(event_id)} if event_id else {}


def _retract_proposal(run: Mapping, context: Mapping, events: list[Mapping]) -> dict | None:
    ref = _failure_reference(run)
    if not _success_reference(ref, context, events):
        return None
    if any(_event_state(event) == "failed" for event in events):
        return None
    existing = mapping(run.get("diagnostic"))
    observed = deepcopy(existing)
    primary = mapping(observed.get("primary"))
    independent_refs = [item for item in mapping(primary.get("evidence")).get("refs") or []
        if not _success_reference(item, context, events)]
    if independent_refs:
        observed["primary"] = {**primary, "location": None,
            "evidence": {**mapping(primary.get("evidence")), "refs": independent_refs}}
    else:
        # 只有成功事件支持的原因不能因去掉引用而变成无须证据的明确原因。
        observed.pop("primary", None)
    observed["origin"] = "correction"
    legacy = run if _current_record(mapping(run.get("result_summary")), context) else {**run, "result_summary": {}}
    observation = normalize_diagnostic(context=context, observation=observed, evidence=events, legacy=legacy)
    if observation["primary"] is not None:
        observation["primary"]["location"] = None
    return {"kind": "retract_location", "rule_id": "retract_success_event_failure_location", "rule_version": 1,
        "reason": "原失败位置引用同次执行的成功事件，未发现其他失败位置证据", "diagnostic": observation}


def propose_historical_correction(run: Mapping, evidence: Sequence[Mapping]) -> dict | None:
    """产出只读更正建议；证据不足时交由普通历史规范化保留缺口。"""
    context = _context(run)
    if context.get("status") not in _FAILED:
        return None
    events = [event for event in evidence if isinstance(event, Mapping) and _current_event(event, context)]
    return _pending_proposal(run, context, events) or _retract_proposal(run, context, events)
