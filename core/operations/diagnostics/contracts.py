"""统一任务诊断契约与独立的载荷校验。"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from functools import lru_cache
from types import MappingProxyType, UnionType
from typing import Annotated, Literal, TypedDict, Union, get_args, get_origin, get_type_hints, is_typeddict

SCHEMA_VERSION = 1
CATALOG_VERSION = 1
MAX_DIAGNOSTIC_DEPTH = 12
MAX_DIAGNOSTIC_BYTES = 64 * 1024
_SIZE_ERROR = "诊断载荷超过 64 KiB"

Category = Literal[
    "configuration", "resource", "transport", "authentication", "account_state",
    "remote_service", "workflow", "local_runtime", "diagnostics", "control",
]
Origin = Literal["structured", "legacy_adapter", "correction"]
IssueKind = Literal["error", "blocked", "control", "diagnostic_gap"]
Resolution = Literal["identified", "coarse", "missing", "conflict"]
Submission = Literal["not_submitted", "submitted", "unobserved"]
Response = Literal["received", "not_received", "unobserved", "not_applicable"]
BusinessResult = Literal["confirmed_success", "confirmed_failure", "unconfirmed", "not_applicable"]
LocalResult = Literal["saved", "save_failed", "not_attempted", "unobserved", "not_applicable"]
CauseRelation = Literal["historical", "child", "recovered", "cleanup"]
EvidenceKind = Literal["event", "run_result", "request"]


class DiagnosticValidationError(ValueError):
    """诊断观察超出约定的结构或大小。"""


def _public_id(value: object, path: str) -> str | None:
    if value is None or (type(value) is int and value == 0) or (type(value) is str and value == "0"):
        return None
    if type(value) is int and 0 < value <= 2**63 - 1:
        return str(value)
    if type(value) is str and re.fullmatch(r"[1-9][0-9]{0,18}", value) and int(value) <= 2**63 - 1:
        return value
    raise DiagnosticValidationError(f"{path} 需要规范的正 bigint 编号")


def _identifier(value: object, path: str) -> str:
    if type(value) is str and re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}", value):
        return value
    raise DiagnosticValidationError(f"{path} 需要结构化标识")


def _operation_name(value: object, path: str) -> str:
    from .catalog import DIAGNOSTIC_OPERATIONS

    name = _identifier(value, path)
    if name not in DIAGNOSTIC_OPERATIONS:
        raise DiagnosticValidationError(f"{path} 需要已登记的诊断动作")
    return name


def _component_name(value: object, path: str) -> str:
    from .catalog import DIAGNOSTIC_COMPONENTS

    name = _identifier(value, path)
    if name not in DIAGNOSTIC_COMPONENTS:
        raise DiagnosticValidationError(f"{path} 需要已登记的诊断组件")
    return name


PublicId = Annotated[str | None, _public_id]
Identifier = Annotated[str, _identifier]
OperationName = Annotated[str, _operation_name]
ComponentName = Annotated[str, _component_name]


class Scope(TypedDict):
    task_type: Identifier
    task_id: PublicId
    run_id: PublicId
    run_uuid: Identifier | None
    execution_id: Identifier | None
    attempt_id: PublicId


class Basis(TypedDict):
    source_token: str | None
    terminal_status: Identifier | None
    execution_id: Identifier | None
    completed_at: str | None
    evidence_tokens: list[str]


class _EvidenceRefFields(TypedDict, total=False):
    event_id: PublicId
    event_uuid: Identifier | None
    task_id: PublicId
    run_id: PublicId
    run_uuid: Identifier | None
    execution_id: Identifier | None
    attempt_id: PublicId
    request_id: Identifier | None
    summary: str


class EvidenceRef(_EvidenceRefFields):
    kind: EvidenceKind


class EvidenceDetails(TypedDict, total=False):
    exception_type: Identifier
    http_status: int
    upstream_code: Identifier
    transport_kind: Identifier
    country: Identifier


class Evidence(EvidenceDetails):
    source: Identifier
    refs: list[EvidenceRef]


class Location(TypedDict):
    step_id: Identifier | None
    stage: Identifier | None
    operation: OperationName | None
    request_id: Identifier | None
    route_attempt_no: int | None
    evidence_ref: EvidenceRef | None


class Issue(TypedDict):
    kind: IssueKind
    category: Category
    reason_code: Identifier
    resolution: Resolution
    component: ComponentName
    location: Location | None
    evidence: Evidence


class ActionFact(TypedDict):
    operation: OperationName
    request_id: Identifier | None
    submission: Submission
    response: Response
    business_result: BusinessResult
    local_result: LocalResult
    evidence_ref: EvidenceRef | None


class _CauseRevision(TypedDict, total=False):
    diagnostic_revision: int


class CauseRef(_CauseRevision):
    relation: CauseRelation
    task_id: PublicId
    run_id: PublicId
    execution_id: Identifier | None
    reason_code: Identifier
    resolution: Resolution
    evidence_ref: EvidenceRef | None


class AggregateCounts(TypedDict, total=False):
    total: int
    succeeded: int
    failed: int
    blocked: int
    skipped: int
    cancelled: int
    pending: int
    unconfirmed: int
    partial: int


class ReasonGroup(TypedDict):
    reason_code: Identifier
    count: int
    samples: Annotated[list[EvidenceRef], 5]


class _DetailFields(TypedDict, total=False):
    team_id: PublicId
    join_request_id: PublicId
    command_id: PublicId


class DetailRef(_DetailFields):
    kind: Literal["task_results", "bulk_items", "child_runs"]
    task_id: PublicId
    run_id: PublicId


class _AggregateTruncation(TypedDict, total=False):
    omitted_group_count: int
    omitted_failed_count: int


class Aggregate(_AggregateTruncation):
    observed_outcome: Identifier | None
    counts: AggregateCounts
    reason_groups: Annotated[list[ReasonGroup], 20]
    detail_ref: DetailRef | None


class TaskDiagnostic(TypedDict):
    schema_version: Literal[1]
    catalog_version: Literal[1]
    origin: Origin
    scope: Scope
    basis: Basis
    primary: Issue | None
    last_success: Location | None
    last_observed_stage: Identifier | None
    actions: list[ActionFact]
    related_causes: list[CauseRef]
    issues: list[Issue]
    aggregate: Aggregate | None


# 观察可只识别条目类型，完整动作事实仍要求显式记录四个状态轴。
_OBSERVATION_DISCRIMINATORS = {EvidenceRef: "kind", ActionFact: "operation"}


@lru_cache(maxsize=None)
def _shape(record_type: type) -> dict:
    return get_type_hints(record_type, include_extras=True)


def _read_fields(value: Mapping, fields: dict, path: str) -> dict:
    items = {}
    try:
        for key in value:
            if type(key) is not str or key not in fields or key in items:
                raise DiagnosticValidationError(f"{path} 存在未登记或重复字段")
            items[key] = value[key]
    except DiagnosticValidationError:
        raise
    except Exception as exc:
        raise DiagnosticValidationError(f"{path} 无法读取诊断对象字段") from exc
    return items


def _copy(value, expected, path: str, depth: int, reserve: Callable[[int], None], sequence_types: tuple[type, ...]):
    if depth > MAX_DIAGNOSTIC_DEPTH:
        raise DiagnosticValidationError("诊断载荷超过最大嵌套层数")

    origin = get_origin(expected)
    if origin in (Union, UnionType):
        return None if value is None else _copy(value, get_args(expected)[0], path, depth, reserve, sequence_types)
    if origin is Annotated:
        base, constraint = get_args(expected)
        if callable(constraint):
            return constraint(value, path)
        if type(value) in sequence_types and len(value) > constraint:
            raise DiagnosticValidationError(f"{path} 超过摘要条数上限")
        return _copy(value, base, path, depth, reserve, sequence_types)
    if origin is Literal:
        if any(type(value) is type(item) and value == item for item in get_args(expected)):
            return value
    elif origin is list and type(value) in sequence_types:
        item_type, = get_args(expected)
        reserve(2 + max(0, len(value) - 1))
        return [_copy(item, item_type, f"{path}[]", depth + 1, reserve, sequence_types) for item in value]
    elif is_typeddict(expected) and isinstance(value, Mapping):
        fields = _shape(expected)
        items = _read_fields(value, fields, path)
        if expected is DetailRef:
            core = {"kind", "task_id", "run_id"}
            allowed = {
                "task_results": (core,),
                "bulk_items": (core | {"command_id"},),
                "child_runs": (core, core | {"team_id", "join_request_id"}),
            }
            kind = items.get("kind")
            if (not isinstance(kind, str) or items.keys() not in allowed.get(kind, ())
                    or any(_public_id(item, path) is None for key, item in items.items() if key != "kind")):
                raise DiagnosticValidationError(f"{path} 缺少准确的明细身份或含不匹配字段")
        discriminator = _OBSERVATION_DISCRIMINATORS.get(expected)
        if discriminator is not None and discriminator not in items:
            raise DiagnosticValidationError(f"{path} 缺少必需字段 {discriminator}")
        reserve(2 + max(0, len(items) - 1) + sum(len(key) + 3 for key in items))
        return {
            key: _copy(items[key], fields[key], f"{path}.{key}", depth + 1, reserve, sequence_types)
            for key in sorted(items)
        }
    elif expected is int and type(value) is int and 0 <= value <= 2**63 - 1:
        return value
    elif expected is str and type(value) is str:
        reserve(len(value) + 2)
        if "\x00" in value:
            raise DiagnosticValidationError(f"{path} 含 JSONB 不支持的空字符")
        return value
    raise DiagnosticValidationError(f"{path} 字段类型或取值无效")


def validate_observation(observation: Mapping | None) -> dict | None:
    """复制受控诊断字段，允许观察缺项。关联判断和缺项归并由规范化处理。"""
    if observation is None:
        return None
    remaining = MAX_DIAGNOSTIC_BYTES

    def reserve(minimum_bytes: int) -> None:
        nonlocal remaining
        remaining -= minimum_bytes
        if remaining < 0:
            raise DiagnosticValidationError(_SIZE_ERROR)

    # 复制时累计字节下限，转义和多字节字符由最终 JSON 编码精确计数。
    # 系统冻结的结果和意图使用 MappingProxyType 与 tuple 表示 JSON。
    sequence_types = (list, tuple) if type(observation) is MappingProxyType else (list,)
    copied = _copy(observation, TaskDiagnostic, "diagnostic", 1, reserve, sequence_types)
    try:
        wire = json.dumps(copied, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
    except (ValueError, UnicodeError) as exc:
        raise DiagnosticValidationError("诊断载荷无法编码为 JSON") from exc
    if len(wire) > MAX_DIAGNOSTIC_BYTES:
        raise DiagnosticValidationError(_SIZE_ERROR)
    return copied


def serialize_observation(observation: Mapping | None) -> dict | None:
    """冻结前生成确定性 JSON 对象。格式错误时保留固定的诊断缺口。"""
    try:
        return validate_observation(observation)
    except DiagnosticValidationError:
        return {"primary": {
            "category": "diagnostics",
            "component": "diagnostics",
            "evidence": {"refs": [], "source": "structured"},
            "kind": "diagnostic_gap",
            "location": None,
            "reason_code": "task_failure_diagnostics_missing",
            "resolution": "missing",
        }}
