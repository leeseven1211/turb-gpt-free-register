"""历史诊断的显式领域登记；不调度任务，也不补猜缺失的执行事实。"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from functools import partial
from importlib import import_module
from types import MappingProxyType


def _identity(value):
    if type(value) is int and value > 0:
        return str(value)
    if isinstance(value, str) and value.isdecimal() and value != "0":
        return value
    return None


_IDENTITY_KEYS = (
    "task_id", "run_id", "run_uuid", "execution_id", "attempt_id", "request_id",
    "step_instance_id", "route_attempt_no", "job_id",
)


def _declared_identity(record: Mapping) -> dict:
    """读取一层声明的身份；scope 由调用方单独合并，避免把其值当成补全值。"""
    result = {}
    for key in _IDENTITY_KEYS:
        value = record.get(key)
        if value is None:
            continue
        if key in {"task_id", "run_id", "attempt_id", "job_id"}:
            value = _identity(value)
        elif key == "route_attempt_no":
            value = str(value) if type(value) is int and value >= 0 else None
        elif not isinstance(value, str) or not value:
            value = None
        if value is not None:
            result[key] = value
    return result


def _evidence_identity_layers(row: Mapping) -> tuple[Mapping, ...]:
    detail = row.get("detail") if isinstance(row.get("detail"), Mapping) else {}
    row_scope = row.get("scope") if isinstance(row.get("scope"), Mapping) else {}
    scope = detail.get("scope") if isinstance(detail.get("scope"), Mapping) else {}
    return tuple(_declared_identity(layer) for layer in (row, row_scope, detail, scope))


def _owned_evidence(run: Mapping, evidence: Sequence[Mapping]) -> list[Mapping]:
    """领域适配器只接触明确属于目标 Run 的有界证据。"""
    run_identity = _declared_identity({**run, "run_id": run.get("run_id") or run.get("id")})
    run_id = run_identity.get("run_id")
    # 未标记的注册归档使用持久化 source_id 作为 job 身份。
    if run.get("source_id") is not None and "job_id" not in run_identity:
        run_identity["job_id"] = _identity(run.get("source_id"))
    result = []
    for row in evidence:
        if not isinstance(row, Mapping) or run_id is None or _identity(row.get("run_id")) != run_id:
            continue
        layers = _evidence_identity_layers(row)
        declared = {}
        invalid = False
        for layer in layers:
            for key, value in layer.items():
                if key in declared and declared[key] != value:
                    invalid = True
                    break
                declared[key] = value
            if invalid:
                break
        if invalid or any(key in run_identity and value != run_identity[key]
                          for key, value in declared.items()):
            continue
        result.append(row)
        if len(result) == 20:
            break
    return result


def _domain_adapter(run: Mapping, evidence: Sequence[Mapping], *, domain: str):
    # 延迟载入避免目录、校验器与适配器相互导入。模块名仅来自下方固定登记。
    adapter = import_module(f"{__package__}.{domain}").historical_observation
    observation = adapter(run, _owned_evidence(run, evidence))
    if observation is None:
        return None
    from ..contracts import serialize_observation

    return serialize_observation({**observation, "origin": "legacy_adapter"})


_DOMAINS = {
    "registration": ("registration", "registration_resume", "sentinel_maintenance_check"),
    "account_setup": (
        "twofa_retry", "account_setup_retry", "password_setup", "password_change", "password_reset_required",
        "twofa_setup", "twofa_change", "email_change",
    ),
    "accounts_health": (
        "live_check", "token_refresh", "plan_check", "account_inspection", "account_inspection_item",
        "account_inspection_batch", "deactivation_mail",
    ),
    "codex": (
        "codex_retry", "codex_token_refresh", "c2a_scan", "c2a_session_reimport",
        "sub2api_scan", "sub2api_sync", "sub2api_manual_upload",
    ),
    "commerce": ("extract_link", "sales_sync"),
    "aggregates": (
        "account_completion", "bulk_mutation", "bulk_terminate", "task_terminate_bulk",
        "team_probe", "team_sync", "team_reverify", "team_join_request", "team_join", "team_invite",
        "team_accept", "team_member_roles", "team_member_leave", "team_outbox_drain",
    ),
}
DIAGNOSTIC_ADAPTERS = MappingProxyType({
    task_type: partial(_domain_adapter, domain=domain)
    for domain, task_types in _DOMAINS.items() for task_type in task_types
})


def adapt_historical_diagnostic(run: Mapping, evidence: Sequence[Mapping] = ()) -> dict | None:
    """补充领域旧字段；返回空时继续由统一规范化器处理原码与证据缺口。"""
    from ..normalize import _current_record_identity

    if _current_record_identity(run, {"run_id": run.get("id")}) is None:
        return None
    adapter = DIAGNOSTIC_ADAPTERS.get(run.get("task_type"))
    return adapter(run, evidence) if adapter is not None else None
