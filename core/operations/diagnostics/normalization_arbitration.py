"""诊断候选证据的优先级、主因和冲突裁决。"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from .legacy import can_refine, issue_from_code, issue_operations
from .normalization_evidence import _MAX_PRIMARY_REFS, _location, _unique_refs
from .normalization_identity import _compatible, _merge_identity


_RESOLUTION_RANK = {"missing": 0, "coarse": 1, "identified": 2, "conflict": 2}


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
