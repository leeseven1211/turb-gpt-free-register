"""关联当前执行的证据，再裁决主原因与其它事实。"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from core.operations.stages import is_task_lifecycle_stage, normalize_stage, normalize_step_state, resolve_step

from .catalog import get_reason
from .contracts import CATALOG_VERSION, SCHEMA_VERSION, DiagnosticValidationError, _public_id, serialize_observation
from .legacy import (
    adapt_legacy,
    can_refine,
    identifier,
    issue_from_code,
    issue_operations,
    mapping,
    operation_name,
    request_observation,
)


_GAP = "task_failure_diagnostics_missing"
_SCOPE_IDS = ("task_id", "run_id", "run_uuid", "execution_id", "attempt_id")
_ACTION_IDS = ("request_id", "route_attempt_no")
_ID_FIELDS = (*_SCOPE_IDS, *_ACTION_IDS, "step_instance_id")
_FAILURE_STATUSES = frozenset({
    "failed", "stopped", "cancelled", "canceled", "interrupted", "deactivated",
    "unsupported", "attention_required", "request_unknown", "manual_reconcile", "partial_success",
    "unknown", "unconfirmed", "password_result_unknown", "password_confirmation_pending",
    "credential_pending_confirmation",
})
_SUCCESS_STATUSES = frozenset({"success", "succeeded"})
_NON_BUSINESS_STAGES = frozenset({"event", "result", "queued", "complete", "interrupted"})
_ACTION_DEFAULTS = {
    "request_id": None, "evidence_ref": None, "submission": "unobserved", "response": "unobserved",
    "business_result": "unconfirmed", "local_result": "unobserved",
}
_RESOLUTION_RANK = {"missing": 0, "coarse": 1, "identified": 2, "conflict": 2}
_MAX_PRIMARY_REFS = 4
_RELATED_EVENT_KINDS = frozenset({"historical", "recovered", "child", "cleanup"})
_ATTEMPT_KEYS = (*_ACTION_IDS, "attempt_id", "step_instance_id")


def _identity(record: Mapping) -> dict:
    result = {}
    for field in _ID_FIELDS:
        value = record.get(field)
        if value is None:
            continue
        if field in {"task_id", "run_id", "attempt_id"}:
            value = _public_id(value, field)
        elif field == "route_attempt_no":
            if type(value) is not int or not 0 <= value <= 2**63 - 1:
                raise DiagnosticValidationError("线路尝试编号无效")
        else:
            value = identifier(value)
            if value is None:
                raise DiagnosticValidationError(f"{field} 关联标识无效")
        if value is not None:
            result[field] = value
    return result


def _compatible(left: Mapping, right: Mapping) -> bool:
    return all(key not in right or value == right[key] for key, value in left.items())


def _merge_identity(*records: Mapping) -> dict | None:
    merged = {}
    try:
        for record in records:
            current = _identity(record)
            if not _compatible(merged, current):
                return None
            merged.update(current)
    except DiagnosticValidationError:
        return None
    return merged


def _record_identity(*records: Mapping) -> dict | None:
    """逐层合并记录本身和 scope；任何明确冲突都使整条事实无效。"""
    if any(not isinstance(record, Mapping) for record in records):
        return None
    return _merge_identity(*(layer for record in records for layer in (record, mapping(record.get("scope")))))


def _record_relation(*records: Mapping) -> str | None:
    layers = [layer for record in records for layer in (record, mapping(record.get("scope")))]
    if any(layer.get(key) is not None for layer in layers
           for key in ("child_task_id", "child_run_id", "child_execution_id")):
        return "child"
    return next((relation for layer in layers
                 if (relation := identifier(layer.get("relation"))) in _RELATED_EVENT_KINDS), None)


def _current_record_identity(*records: Mapping) -> dict | None:
    """历史、恢复、子任务和清理记录不能重新作为当前执行的主因。"""
    return None if _record_relation(*records) else _record_identity(*records)


def _event_id(value: object) -> str | None:
    try:
        return _public_id(value, "event_id")
    except DiagnosticValidationError:
        return None


def _reference(identity: Mapping, *, event_id: str | None, event_uuid: str | None, scope: Mapping) -> dict | None:
    if not event_id and not event_uuid:
        return None
    # Run UUID 来自已经核验同一 run_id 的上下文。未记录的 execution/request 不回填。
    return {
        "kind": "event", "event_id": event_id,
        **({"event_uuid": event_uuid} if event_uuid else {}),
        **({"run_uuid": scope["run_uuid"]} if scope.get("run_uuid") else {}),
        **{key: identity[key] for key in (*_SCOPE_IDS, "request_id") if key in identity},
    }


def _location(record: Mapping | None) -> dict | None:
    if not record or not any(value is not None for value in record.values()):
        return None
    return {key: record.get(key) for key in (
        "step_id", "stage", "operation", "request_id", "route_attempt_no", "evidence_ref",
    )}


def _unique_refs(refs) -> list[dict]:
    result = []
    seen = set()
    for ref in refs:
        if not ref:
            continue
        if ref.get("event_id") is not None:
            key = ("event_id", ref["event_id"])
        elif ref.get("event_uuid") is not None:
            key = ("event_uuid", ref["event_uuid"])
        else:
            key = tuple(sorted((field, value) for field, value in ref.items() if field != "summary"))
        if key not in seen:
            seen.add(key)
            result.append(ref)
    return result


@dataclass
class _Event:
    identity: dict
    raw_type: str
    state: str | None
    stage: str | None
    location: dict | None
    ref: dict | None
    issue: dict | None
    relation: str | None
    child_scope: dict
    plan_country: str | None = None


def _event_state(event_type: str, detail: Mapping) -> str | None:
    type_state = normalize_step_state(event_type.removeprefix("stage.")) if event_type.startswith("stage.") else None
    detail_state = normalize_step_state(detail.get("step_state") or detail.get("state_after"))
    if type_state and detail_state and type_state != detail_state:
        return None
    if type_state:
        return type_state
    if event_type == "remote.receipt_received" and detail.get("outcome") == "rejected":
        return "failed"
    if event_type == "request.failed":
        return "failed"
    if event_type in {"diagnostic.observation", "legacy.progress"} or event_type.startswith("run."):
        return None
    return detail_state


def _event_fact(event: Mapping, *, scope: Mapping, scope_ids: Mapping) -> _Event | None:
    detail = mapping(event.get("detail"))
    identity = _record_identity(event, detail)
    if identity is None or not _compatible(identity, scope_ids):
        return None
    # 存储提供同 Run 的原始事件。无 Run 或只有 task_id 不能证明归属。
    if not scope_ids.get("run_id") or identity.get("run_id") != scope_ids["run_id"]:
        return None
    raw_type = identifier(event.get("event_type")) or ""
    state = _event_state(raw_type, detail)
    stage = identifier(detail.get("raw_stage") or event.get("raw_stage") or event.get("stage"))
    plan_country = None
    if scope["task_type"] == "plan_check" and raw_type in {"promotion.query.recorded", "note.warning"}:
        from core.accounts.plans.errors import country_plan_event

        country_fact = country_plan_event({**event, "detail": dict(detail)})
        if country_fact:
            country, succeeded = country_fact
            expected_state = "success" if succeeded else "failed"
            if state in (None, expected_state):
                plan_country, state, stage = country, expected_state, "plan_check"
    if raw_type == "diagnostic.observation" or raw_type.startswith("run.") or stage in _NON_BUSINESS_STAGES:
        stage = None
    if is_task_lifecycle_stage(scope["task_type"], stage):
        stage = None
    operation = "plan_check" if plan_country else operation_name(detail) or operation_name(event)
    code = identifier(detail.get("reason_code") or detail.get("cause_code") or detail.get("error_code")
                      or event.get("reason_code") or event.get("cause_code"))
    fields = detail
    source = "failure_event"
    if state == "failed":
        for record in (detail, *(mapping(detail.get(key)) for key in (
            "request_diagnostics", "auth_diagnostics", "cause_diagnostics",
        ))):
            request_code, request_operation, request_fields = request_observation(record)
            if request_code is None:
                continue
            declared = _current_record_identity(record)
            if declared is None:
                continue
            request_identity = _merge_identity(identity, declared)
            if request_identity is None or not _compatible(request_identity, scope_ids):
                continue
            if operation and operation != request_operation:
                continue
            if code:
                saved = issue_from_code(code, source=source)
                if saved["resolution"] == "identified" or (
                    saved["resolution"] == "coarse"
                    and not can_refine(saved, operation=request_operation)
                ):
                    continue
            operation, code, fields, identity = request_operation, request_code, request_fields, request_identity
            source = "failure_request"
            break
        if code is None:
            # 普通事件的顶层 error_code 可由旧分类器写入，保留其来源。
            fallback = identifier(event.get("error_code"))
            if fallback:
                code, source = fallback, "legacy_event"
    ref = _reference(identity, event_id=_event_id(event.get("id") or event.get("event_id")),
                     event_uuid=identifier(event.get("event_uuid")), scope=scope)
    location = None
    if stage or operation:
        location = _location({
            "step_id": resolve_step(scope["task_type"], stage, dict(detail)) if stage else None,
            "stage": stage, "operation": operation, "request_id": identity.get("request_id"),
            "route_attempt_no": identity.get("route_attempt_no"), "evidence_ref": ref,
        })
    issue = None
    if state == "failed" and code:
        issue = issue_from_code(code, source=source, location=location, refs=[ref] if ref else [], fields=fields,
                                provider=identifier(detail.get("provider") or event.get("provider")))
    layers = (detail, mapping(detail.get("scope")), event, mapping(event.get("scope")))
    child_scope = {}
    for key in ("task_id", "run_id", "execution_id"):
        value = next((layer[f"child_{key}"] for layer in layers if layer.get(f"child_{key}") is not None), None)
        child_scope[key] = identifier(value) if key == "execution_id" else _event_id(value)
    relation = _record_relation(detail, event)
    if relation is None and stage == "cleanup":
        relation = "cleanup"
    return _Event(identity, raw_type, state, stage, location, ref, issue, relation, child_scope, plan_country)


def _ref_index(rows: Sequence[Mapping], events: list[_Event]) -> dict:
    # 本批已读取但归属校验失败的行，不能从归档引用路径重新进入。
    index = {
        (field, key): None for row in rows
        for field, key in (
            ("event_id", _event_id(row.get("id") or row.get("event_id"))),
            ("event_uuid", identifier(row.get("event_uuid"))),
        ) if key
    }
    index.update({
        (field, event.ref[field]): event
        for event in events if event.ref
        for field in ("event_id", "event_uuid") if event.ref.get(field)
    })
    return index


def _same_action(left: _Event, right: _Event) -> bool:
    if not left.location or not right.location or left.stage != right.stage:
        return False
    if left.plan_country != right.plan_country:
        return False
    fields = ("execution_id", "attempt_id", "step_instance_id", *_ACTION_IDS)
    return (
        left.location["operation"] == right.location["operation"]
        and any(left.identity.get(key) is not None for key in fields)
        and all(left.identity.get(key) == right.identity.get(key) for key in fields)
    )


def _mark_recoveries(events: Sequence[_Event]) -> None:
    pending = []
    for event in events:
        if event.relation is not None:
            continue
        if event.state == "failed":
            pending.append(event)
        elif event.state == "success":
            for failure in pending:
                if _same_action(failure, event):
                    failure.relation = "recovered"
            pending = [failure for failure in pending if failure.relation is None]


def _current_request(identity: Mapping, current: Mapping) -> bool:
    if not _compatible(identity, current):
        return False
    if not any(key in current for key in _ATTEMPT_KEYS):
        return True
    return all(identity.get(key) == value for key, value in current.items() if key not in {
        "task_id", "run_id", "run_uuid",
    })


def _verified_ref(
    ref: Mapping, *, identity: Mapping, event_index: Mapping, target: str | None = None,
    claimed_issue: Mapping | None = None,
) -> dict | None:
    ref_ids = _merge_identity(ref)
    if ref_ids is None or not _compatible(ref_ids, identity):
        return None
    if ref.get("kind") != "event":
        return dict(ref)
    keys = [(key, ref[key]) for key in ("event_id", "event_uuid") if ref.get(key)]
    if any(key in event_index and event_index[key] is None for key in keys):
        return None
    matching = [event_index.get(key) for key in keys]
    event = next((found for found in matching if found is not None), None)
    if event is None:
        # 归档引用仍可凭已有 Run 身份保留。
        in_run = any(identity.get(key) is not None and identity[key] == ref_ids.get(key)
                     for key in ("run_id", "run_uuid"))
        return dict(ref) if in_run and (target != "failure" or _current_request(ref_ids, identity)) else None
    if any(found is not event for found in matching if found is not None):
        return None
    if any(ref.get(key) and event.ref.get(key) != ref[key] for key in ("event_id", "event_uuid")):
        return None
    if not _compatible(ref_ids, event.identity) or not _compatible(event.identity, identity):
        return None
    if target == "failure" and (
        (event.state != "failed" and event.raw_type != "diagnostic.observation")
        or event.relation is not None or not _current_request(event.identity, identity)
    ):
        return None
    if claimed_issue is not None and not _supports_claimed_location(event, claimed_issue):
        return None
    if target == "success" and (event.state != "success" or event.relation is not None):
        return None
    return {**event.ref, **({"summary": ref["summary"]} if ref.get("summary") else {})}


def _supports_claimed_location(event: _Event, claim: Mapping) -> bool:
    location = event.location or {}
    claimed_location = claim.get("location") or {}
    stage, claimed_stage = location.get("stage"), claimed_location.get("stage")
    if stage and claimed_stage and normalize_stage(stage) != normalize_stage(claimed_stage):
        return False
    operations = issue_operations(claim)
    operation = location.get("operation")
    return not (operation and operations and operation not in operations)


def _structured_issue(authored: Mapping, *, current: Mapping, event_index: Mapping) -> dict | None:
    code = authored.get("reason_code")
    if not code:
        return None
    evidence = mapping(authored.get("evidence"))
    location = _location(authored.get("location"))
    supplied_refs = list(evidence.get("refs", []))
    if location and location["evidence_ref"]:
        supplied_refs.insert(0, location["evidence_ref"])
    refs = []
    for original in supplied_refs:
        ref = _verified_ref(original, identity=current, event_index=event_index,
                            target="failure", claimed_issue=authored)
        if (location or {}).get("evidence_ref") == original:
            location = _location({**location, "evidence_ref": ref}) if ref else None
        if ref:
            refs.append(ref)
    if supplied_refs and not refs:
        return None
    return issue_from_code(
        code, source=evidence.get("source") or "structured", authored=authored,
        location=location, refs=_unique_refs(refs)[:_MAX_PRIMARY_REFS], fields=evidence,
    )


def _cause_ref(event: _Event, relation: str) -> dict:
    issue = event.issue
    target = event.child_scope if relation == "child" else event.identity
    return {
        "relation": relation, **{key: target.get(key) for key in ("task_id", "run_id", "execution_id")},
        "reason_code": issue["reason_code"], "resolution": issue["resolution"], "evidence_ref": event.ref,
    }


@dataclass(frozen=True)
class _Candidate:
    issue: dict
    identity: Mapping

    @property
    def precision(self) -> int:
        return _RESOLUTION_RANK[self.issue["resolution"]]

    @property
    def source(self) -> str:
        return self.issue["evidence"]["source"]

    @property
    def source_rank(self) -> int:
        return {"legacy_text": 0, "legacy_event": 1, "legacy_code": 2, "legacy_request": 2}.get(self.source, 3)


def _event_refs(issue: Mapping) -> set:
    return {
        (key, ref[key]) for ref in issue["evidence"]["refs"] if ref["kind"] == "event"
        for key in ("event_id", "event_uuid") if ref.get(key) is not None
    }


def _referenced_identity(issue: Mapping, event_index: Mapping) -> dict:
    identities = []
    for ref in issue["evidence"]["refs"]:
        event = event_index.get(("event_id", ref.get("event_id"))) or event_index.get(
            ("event_uuid", ref.get("event_uuid"))
        )
        ref_ids = event.identity if event else _merge_identity(ref)
        if ref_ids:
            identities.append(ref_ids)
    if not identities:
        return {}
    return {
        key: value for key, value in identities[0].items()
        if all(identity.get(key) == value for identity in identities)
    }


def _same_attempt(left: _Candidate, right: _Candidate) -> bool:
    if not _compatible(left.identity, right.identity):
        return False
    if _event_refs(left.issue) & _event_refs(right.issue):
        return True
    left_request, right_request = left.identity.get("request_id"), right.identity.get("request_id")
    if left_request or right_request:
        return left_request == right_request
    # 线路、Run 尝试和执行编号的范围较宽，不能单凭这些编号把两份请求合并。
    step = left.identity.get("step_instance_id")
    return bool(step and step == right.identity.get("step_instance_id"))


def _supports_primary(anchor: _Candidate, candidate: _Candidate) -> bool:
    primary, issue = anchor.issue, candidate.issue
    if _event_refs(primary) & _event_refs(issue):
        return True
    if primary["resolution"] == "missing" or primary["reason_code"] == issue["reason_code"]:
        return True
    current = primary.get("location") or {}
    other = issue.get("location") or {}
    if issue_operations(primary):
        return can_refine(primary, operation=other.get("operation"))
    if current.get("stage"):
        return current["stage"] == other.get("stage")
    return primary["resolution"] != "identified"


def _refines(coarse: _Candidate, precise: _Candidate) -> bool:
    return (
        coarse.precision == 1 and precise.precision == 2
        and can_refine(coarse.issue, operation=(precise.issue.get("location") or {}).get("operation"))
        and _same_attempt(coarse, precise)
    )


def _with_support(issue: dict, used: Sequence[_Candidate]) -> dict:
    evidence = issue["evidence"]
    support = [ref for candidate in used for ref in candidate.issue["evidence"]["refs"]]
    if not support:
        return issue
    location_ref = (issue.get("location") or {}).get("evidence_ref")
    refs = _unique_refs([location_ref, *evidence["refs"], *support])[:_MAX_PRIMARY_REFS]
    return {**issue, "evidence": {**evidence, "refs": refs}}


def _arbitrate(candidates: list[_Candidate], anchor: _Candidate | None) -> tuple[dict | None, list[dict]]:
    eligible, secondary = [], []
    for candidate in candidates:
        if anchor is None or candidate is anchor or _supports_primary(anchor, candidate):
            eligible.append(candidate)
        elif candidate.source_rank >= 2:
            secondary.append(candidate.issue)
    if not eligible:
        return None, secondary

    # 已关联的细因先从直接证据取得支持。旧报码只约束没有直接支持的旧请求。
    declared = [
        candidate for candidate in eligible
        if candidate.source == "legacy_code" and candidate.precision == 1 and issue_operations(candidate.issue)
    ]
    ranked = []
    for candidate in eligible:
        used = []
        if candidate.source == "legacy_request":
            used = [other for other in eligible if _refines(other, candidate)]
            if declared and not any(other.source_rank == 3 for other in used):
                operation = (candidate.issue.get("location") or {}).get("operation")
                if not any(
                    can_refine(item.issue, operation=operation) and _compatible(item.identity, candidate.identity)
                    and (not item.identity.get("request_id") or _same_attempt(item, candidate))
                    for item in declared
                ):
                    secondary.append(candidate.issue)
                    continue
        # 已明确关联的具体请求继承通报码证据的优先级，并保留实际采用的引用。
        rank = candidate.precision > 0, max([candidate.source_rank, *(other.source_rank for other in used)])
        ranked.append((rank, candidate, used))
    highest = max(rank for rank, _, _ in ranked)
    finalists = [(candidate, used) for rank, candidate, used in ranked if rank == highest]
    finalist_codes = {candidate.issue["reason_code"] for candidate, _ in finalists}
    secondary.extend(
        candidate.issue for rank, candidate, _ in ranked
        if rank != highest and candidate.source == "legacy_request" and candidate.precision == 2
        and candidate.issue["reason_code"] not in finalist_codes
    )
    survivors = []
    for candidate, used in finalists:
        if candidate.precision == 1 and any(
            other.precision == 2
            and can_refine(candidate.issue, operation=(other.issue.get("location") or {}).get("operation"))
            and (_same_attempt(candidate, other) or (candidate is anchor and other.source_rank == 3))
            for other, _ in finalists
        ):
            continue
        survivors.append(_with_support(candidate.issue, used))
    primary, remainder = _choose(survivors)
    return primary, [*secondary, *remainder]


def _shared_location(issues: Sequence[Mapping]) -> dict | None:
    locations = [issue.get("location") or {} for issue in issues]
    return _location({
        key: value for key, value in locations[0].items()
        if key != "evidence_ref" and all(location.get(key) == value for location in locations)
    })


def _choose(candidates: list[dict]) -> tuple[dict | None, list[dict]]:
    if not candidates:
        return None, []
    strongest = max(_RESOLUTION_RANK[item["resolution"]] for item in candidates)
    finalists = [item for item in candidates if _RESOLUTION_RANK[item["resolution"]] == strongest]
    reasons = {item["reason_code"] for item in finalists}
    first = finalists[0]
    if len(finalists) == 1:
        return first, [item for item in candidates if item["reason_code"] not in reasons]
    refs = _unique_refs(ref for item in finalists for ref in item["evidence"]["refs"])[:_MAX_PRIMARY_REFS]
    shared = _shared_location(finalists)
    if len(reasons) == 1:
        # 相同细因可共同证明已知动作，无法凭事件次序选定其中一个请求。
        fields = {
            key: value for key, value in first["evidence"].items() if key != "refs"
            and all(item["evidence"].get(key) == value for item in finalists)
        }
        fields.setdefault("source", first["evidence"]["source"])
        loc = first["location"] if all(item["location"] == first["location"] for item in finalists) else shared
        return {**first, "location": loc, "evidence": {**fields, "refs": refs}}, [
            item for item in candidates if item["reason_code"] not in reasons
        ]
    # 不在彼此冲突的原因之间按时间猜选。位置必须由全部候选共同支持。
    primary = issue_from_code("diagnostic_evidence_conflict", source="conflicting_evidence",
                              location=shared, refs=refs)
    return primary, candidates


def _scope_and_basis(context: Mapping) -> tuple[dict, dict, dict]:
    declared = {**mapping(context.get("scope")), **context}
    identity = _identity(declared)
    scope = {
        "task_type": identifier(declared.get("task_type")) or "unknown",
        **{key: identity.get(key) for key in _SCOPE_IDS},
    }
    completed_at = context.get("completed_at")
    if isinstance(completed_at, date):
        completed_at = completed_at.isoformat()
    basis = {
        "source_token": context.get("source_token"),
        "terminal_status": identifier(context.get("status") or context.get("terminal_status")),
        "execution_id": scope["execution_id"], "completed_at": completed_at,
        "evidence_tokens": list(context.get("evidence_tokens") or []),
    }
    return scope, basis, identity


def normalize_diagnostic(
    *, context: Mapping, observation: Mapping | None, evidence: Sequence[Mapping], legacy: Mapping,
) -> dict:
    """规范化当前 Run 的证据。原结算和旧恢复策略独立保留。"""
    scope, basis, identity = _scope_and_basis(context)
    observation = serialize_observation(observation) or {}
    observed_scope = mapping(observation.get("scope"))
    merged_scope = _merge_identity(identity, observed_scope)
    if merged_scope is None or observed_scope.get("task_type") not in (None, scope["task_type"]):
        observation, merged_scope = {}, identity

    ordered = list(evidence)
    if ordered and all(_event_id(row.get("id")) for row in ordered):
        ordered.sort(key=lambda row: int(row["id"]))
    scope_ids = {key: merged_scope[key] for key in _SCOPE_IDS if key in merged_scope}
    events = [fact for row in ordered if (fact := _event_fact(row, scope=scope, scope_ids=scope_ids)) is not None]
    _mark_recoveries(events)
    index = _ref_index(ordered, events)

    observed_primary = mapping(observation.get("primary"))
    location = mapping(observed_primary.get("location"))
    observed_identity = _merge_identity(merged_scope, mapping(location.get("evidence_ref")), location)
    anchor = None
    if observed_identity is not None:
        primary_observation = _structured_issue(observed_primary, current=observed_identity, event_index=index)
        if primary_observation:
            referenced = _referenced_identity(primary_observation, index)
            anchor = _Candidate(primary_observation, _merge_identity(observed_identity, referenced) or observed_identity)
    current = anchor.identity if anchor else merged_scope
    primary_refs = _event_refs(anchor.issue) if anchor else set()

    failures, candidates = [], [anchor] if anchor else []
    related = [*observation.get("related_causes", [])]
    for event in events:
        if event.state != "failed":
            continue
        if event.relation:
            if event.issue:
                related.append(_cause_ref(event, event.relation))
        elif _current_request(event.identity, current) or (
            event.ref and any((key, event.ref.get(key)) in primary_refs for key in ("event_id", "event_uuid"))
        ):
            failures.append(event)
            if event.issue:
                candidates.append(_Candidate(event.issue, event.identity))

    def legacy_identity(*records: Mapping) -> dict | None:
        resolved = _current_record_identity(*records)
        return resolved if resolved is not None and _current_request(resolved, current) else None

    summary = mapping(legacy.get("result_summary"))
    if (legacy_ids := _current_record_identity(legacy)) is None or not _compatible(legacy_ids, current):
        legacy, summary = {}, {}
    elif (summary_ids := _current_record_identity(legacy, summary)) is None or not _compatible(summary_ids, current):
        legacy, summary = {**legacy, "result_summary": {}}, {}
    old_event = _event_id(legacy.get("failure_event_id") or summary.get("failure_event_id"))
    referred = index.get(("event_id", old_event)) if old_event else None
    if referred is None or referred.relation is None:
        old_candidates = adapt_legacy(
            legacy, scope=scope, terminal_status=basis["terminal_status"],
            resolve_identity=legacy_identity,
        )
        candidates.extend(_Candidate(issue, ids) for issue, ids in old_candidates)

    primary, issues = _arbitrate(candidates, anchor)
    issues.extend(issue for item in observation.get("issues", [])
                  if (issue := _structured_issue(item, current=scope_ids, event_index=index)) is not None)
    status = basis["terminal_status"]
    if status in _SUCCESS_STATUSES and primary:
        if primary["reason_code"] != _GAP:
            issues.insert(0, primary)
        primary = None
    if primary is None and status in _FAILURE_STATUSES:
        # 单个明确失败事件可证明位置，其正文和其它事件不参与推断具体原因。
        positions = [event for event in failures if event.location]
        failure = positions[0] if len(positions) == 1 else None
        primary = issue_from_code(_GAP, source="failure_event" if failure else "legacy_adapter",
                                  location=failure.location if failure else None,
                                  refs=[failure.ref] if failure and failure.ref else [])

    last_success = _location(observation.get("last_success"))
    if last_success and last_success["evidence_ref"]:
        ref = _verified_ref(last_success["evidence_ref"], identity=scope_ids, event_index=index, target="success")
        last_success = _location({**last_success, "evidence_ref": ref}) if ref else None
    if last_success is None:
        last_success = next((event.location for event in reversed(events)
                             if event.state == "success" and event.location and event.relation is None), None)
    progress = next((event.stage for event in reversed(events) if event.stage), None)
    actions = []
    for fact in observation.get("actions", []):
        ref = fact.get("evidence_ref")
        if ref:
            action_identity = _merge_identity(scope_ids, fact)
            ref = _verified_ref(ref, identity=action_identity, event_index=index) if action_identity is not None else None
            if not ref:
                continue
        actions.append({**_ACTION_DEFAULTS, **fact, "evidence_ref": ref})

    origin = "legacy_adapter"
    if observation.get("origin") == "correction":
        origin = "correction"
    elif primary is not None:
        origin = "legacy_adapter" if primary["evidence"]["source"].startswith("legacy") else "structured"
    elif observation or last_success:
        origin = "structured"

    def unique_records(records):
        # 同一规范结果可再次穿过存储核验；只合并完全相同的事实，保留不同身份或证据。
        result = []
        for record in records:
            if record not in result:
                result.append(record)
        return result

    return {
        "schema_version": SCHEMA_VERSION, "catalog_version": CATALOG_VERSION,
        "origin": origin, "scope": scope, "basis": basis,
        "primary": primary, "last_success": last_success,
        "last_observed_stage": progress or observation.get("last_observed_stage") or identifier(legacy.get("progress_stage")),
        "actions": actions, "related_causes": unique_records(related), "issues": unique_records(issues),
        "aggregate": observation.get("aggregate"),
    }
