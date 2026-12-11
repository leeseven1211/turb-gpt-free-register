# -*- coding: utf-8 -*-
"""统一任务阶段定义和 D 窗口诊断事件契约。

任务执行器仍可使用自己的内部函数，但写事件和展示时必须映射到这里的稳定阶段。
这样注册、继续注册、Codex 补跑和账号配置补跑复用同一套术语，前端不再从日志文本猜步骤。
"""
from __future__ import annotations

from typing import Any

from .stage_catalog import (
    DIAGNOSTIC_CONTEXT_FIELDS as DIAGNOSTIC_CONTEXT_FIELDS,
    DIAGNOSTIC_TRIGGER_STATUSES as DIAGNOSTIC_TRIGGER_STATUSES,
    ERROR_FIELDS as ERROR_FIELDS,
    EVENT_BASE_FIELDS as EVENT_BASE_FIELDS,
    EVENT_TYPES as EVENT_TYPES,
    FLOW_VERSION as FLOW_VERSION,
    PASSWORD_COMPLETION_STAGES as PASSWORD_COMPLETION_STAGES,
    PASSWORD_RESET_AUTH_STAGES as PASSWORD_RESET_AUTH_STAGES,
    PASSWORD_RESET_SUB_STAGES as PASSWORD_RESET_SUB_STAGES,
    REGISTRATION_AUTH_STAGES as REGISTRATION_AUTH_STAGES,
    STAGE_EVENT_FIELDS as STAGE_EVENT_FIELDS,
    STEP_STATES as STEP_STATES,
    WAIT_REASONS as WAIT_REASONS,
    build_stages as _build_stages,
)
from .stage_presentation import build_presentation_conditions as _build_presentation_conditions
from .stage_templates import build_task_templates as _build_task_templates


STAGES: dict[str, dict[str, str]] = _build_stages()

ALIASES = {
    "running": "queued",
    "network_route": "network",
    "driver": "browser",
    "reauth": "login_password",
    "roxy_fallback": "browser",
    "plan_request": "plan_check",
}

_FLOW = dict[str, tuple[dict[str, Any], ...]]


def _step(step_id: str, label: str, group: str, *raw_stages: str, depends_on: tuple[str, ...] = ()) -> dict[str, Any]:
    """构建一个规范业务步骤。

    模板保留 ``raw_stages``，因为一个业务步骤可能对应多个 raw stage，
    后续投影仍需显示实际发生的具体阶段。
    """
    raw_values = list(raw_stages or (step_id,))
    return {
        "id": step_id,
        "step_id": step_id,
        "key": "complete" if step_id == "result" else raw_values[0],  # 兼容旧版 flow_for() 返回值
        "label": label,
        "group": group,
        "raw_stages": raw_values,
        "depends_on": tuple(depends_on),
    }


def _result() -> dict[str, Any]:
    return _step("result", "结果", "system", "complete", "interrupted", "cancelling")


def _flow(*steps: dict[str, Any]) -> tuple[dict[str, Any], ...]:
    return (*steps, _result())


def _s(step_id: str, *raw: str, depends_on: tuple[str, ...] = ()) -> dict[str, Any]:
    info = STAGES.get(step_id, {})
    return _step(step_id, info.get("label", step_id), info.get("group", "other"), *(raw or (step_id,)), depends_on=depends_on)


# 这里是唯一模板源。即使执行器新增 raw stage，也保持业务 ID 稳定；
# 列表覆盖 operation 层当前发出的全部任务类型，包括此前缺失的两个 change 变体。
TASK_TEMPLATES: _FLOW = _build_task_templates(_step, _flow, _s)

# 公开兼容视图仍保留 raw stage 元组，供只需要旧诊断词汇的调用方使用；
# 新投影统一读取模板。
TASK_FLOWS: dict[str, tuple[str, ...]] = {
    task_type: tuple(raw for step in flow for raw in step["raw_stages"])
    for task_type, flow in TASK_TEMPLATES.items()
}

_PRESENTATION_CONDITIONS = _build_presentation_conditions()


def stage_presentation_for(task_type: str, step_id: str) -> dict[str, Any]:
    """返回展示约定；runtime_contract 不代表执行事件或顺序已确认。"""
    known = step_id in {item["id"] for item in TASK_TEMPLATES.get(task_type, ())}
    condition = _PRESENTATION_CONDITIONS.get(task_type, {}).get(step_id)
    kind = "result" if step_id == "result" else "conditional" if condition else "stage" if known else "unknown"
    if task_type == "account_completion" and step_id in {"refresh_dispatch", "account_setup_dispatch", "codex_dispatch"}:
        kind = "child_task"
    return {
        "kind": kind,
        "condition_label": condition[0] if condition else None,
        "condition_config": condition[1] if condition else None,
        "condition_plan": condition[2] if condition else (),
        "source": "runtime_contract" if known else "unknown",
    }


def normalize_stage(stage: Any) -> str:
    value = str(stage or "event").strip().lower().removesuffix("_result")
    return ALIASES.get(value, value)


def normalize_step_state(state: Any) -> str | None:
    """返回任务步骤协议允许的五态；无效值不进入事件投影。"""
    value = str(state or "").strip().lower()
    return value if value in STEP_STATES else None


def normalize_wait_reason(reason: Any) -> str:
    value = str(reason or "").strip().lower()
    return value if value in WAIT_REASONS else "unknown"


def stage_label(stage: Any) -> str:
    key = normalize_stage(stage)
    return STAGES.get(key, {}).get("label") or key


def flow_for(task_type: Any, run: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """返回任务的规范 v2 业务模板。

    只有 run summary 明确提供计划子集时才过滤计划项；实际观测到的 raw
    stage 不在这里丢弃，投影层会追加动态节点，避免执行器更新抹掉证据。
    """
    task_key = str(task_type or "").strip().lower()
    flow = TASK_TEMPLATES.get(task_key, _flow())
    summary_value = (run or {}).get("result_summary")
    result_summary = summary_value if isinstance(summary_value, dict) else {}
    data_value = (run or {}).get("data")
    data = data_value if isinstance(data_value, dict) else {}
    if task_key == "sales_sync":
        # 只使用本 Run 冻结的操作；未知操作保留条件未知，实际事件由投影补回。
        action = data.get("action")
        selected = "sales_listing" if action == "list" else (
            "sales_archive" if data.get("archive_only") else "sales_sync"
        ) if action == "sync" else None
        if selected:
            flow = tuple(item for item in flow if item["id"] in {"preflight", selected, "result"})
    config_value = data.get("config_snapshot") or (run or {}).get("config_snapshot")
    config = config_value if isinstance(config_value, dict) else {}
    registration_driver = str(config.get("registration_driver") or "").lower()
    if task_key in {"registration", "registration_resume"} and registration_driver == "sentinel_rs":
        # Rust 内核不启动浏览器；它的预热/认证阶段由 authenticate 承载。
        flow = tuple(item for item in flow if item["id"] != "browser")
    password_driver = str(result_summary.get("password_driver") or config.get("password_driver") or "").lower()
    twofa_driver = str(result_summary.get("twofa_driver") or config.get("twofa_driver") or "").lower()
    if (
        task_key in {"password_setup", "password_change", "password_reset_required", "account_setup_retry", "account_completion"}
        and password_driver == "protocol"
        and not result_summary.get("browser_opened")
        and not data.get("force_twofa_change")
        and (task_key in {"password_setup", "password_change", "password_reset_required"} or twofa_driver not in {"browser", "roxy", "roxybrowser", "browser_fallback"})
    ):
        flow = tuple(item for item in flow if item["id"] != "browser")
    if task_key == "codex_retry" and run is not None:
        if not (config.get("auto_upload_sub2api") or result_summary.get("sub2api_sync")):
            flow = tuple(item for item in flow if item["id"] != "sub2api_sync")
    planned_value = result_summary.get("planned_steps")
    planned_steps = planned_value if isinstance(planned_value, (list, tuple)) else []
    planned = {str(value).strip().lower() for value in planned_steps if str(value).strip()}
    if not planned or task_key not in {"password_setup", "password_change", "password_reset_required", "twofa_setup", "twofa_change", "twofa_retry", "account_setup_retry", "account_completion"}:
        return [dict(item, raw_stages=list(item["raw_stages"])) for item in flow]
    allowed = set()
    # planned_steps 使用 operation 层名称而非 UI ID；在此做兼容翻译，
    # 保证模板和投影共用一套定义，明确收窄的计划不会重新展示全部分支。
    if task_key == "password_setup":
        allowed = {"network", "browser", "authenticate", "set_password"}
    elif task_key in {"password_change", "password_reset_required"}:
        allowed = {"network", "browser", "authenticate", "set_password", "password_completion"}
    elif task_key in {"twofa_setup", "twofa_change", "twofa_retry", "account_setup_retry"}:
        allowed = {"network"}
        if "plan_check" in planned:
            allowed.add("plan_check")
        if "password" in planned:
            allowed |= {"browser", "authenticate", "set_password"}
        if "twofa" in planned:
            allowed |= {"browser", "authenticate", "set_twofa"}
        # 没有计划详情时使用规范形状；有计划详情时，省略项表示明确跳过。
    elif task_key == "account_completion":
        allowed = {"plan"}
        if "refresh_at" in planned:
            allowed.add("refresh_dispatch")
        if "account_setup" in planned:
            allowed.add("account_setup_dispatch")
        if "plan_check" in planned:
            allowed |= {"network", "plan_check"}
        if "password" in planned:
            allowed |= {"browser", "authenticate", "set_password"}
        if "twofa" in planned:
            allowed |= {"set_twofa"}
        if "codex" in planned:
            allowed.add("codex_dispatch")
    return [dict(item, raw_stages=list(item["raw_stages"])) for item in flow if item["id"] in allowed or item["id"] == "result"]


def step_for_raw_stage(task_type: Any, raw_stage: Any, run: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """将执行器阶段解析为共享业务步骤描述。

    函数无副作用，operation 写入方和日志补全可与进度投影使用同一映射。
    未知阶段返回 ``None``，由投影层创建动态节点，不会静默归入邻近阶段。
    """
    raw = normalize_stage(raw_stage)
    for item in flow_for(task_type, run):
        if raw in {normalize_stage(value) for value in item.get("raw_stages", [])}:
            return item
    return None


def business_step_id(task_type: Any, raw_stage: Any, run: dict[str, Any] | None = None) -> str | None:
    """返回已知 raw stage 对应的稳定业务 ID。"""
    item = step_for_raw_stage(task_type, raw_stage, run)
    return item.get("id") if item else None


_ACCOUNT_SETUP_TASK_TYPES = {
    "account_setup_retry", "password_setup", "password_change", "password_reset_required",
    "twofa_setup", "twofa_change", "twofa_retry",
}


def is_task_lifecycle_stage(task_type: Any, stage: Any) -> bool:
    """账号配置执行器的外层起止记录不代表某个业务步骤已经开始。"""
    task_key = str(task_type or "").strip().lower()
    return normalize_stage(stage) == "account_setup" and task_key in _ACCOUNT_SETUP_TASK_TYPES


def resolve_step(task_type: Any, stage: Any, detail: dict[str, Any] | None = None, run: dict[str, Any] | None = None) -> str | None:
    """将 raw event 解析为稳定的顶层业务步骤 ID。

    worker 已发出稳定 ID 时优先使用 ``detail.step_id``；其余兼容别名与
    读侧投影一致。未知阶段返回 ``None``，调用方可保留为动态节点。
    """
    detail_value = detail if isinstance(detail, dict) else {}
    task_key = str(task_type or "").strip().lower()
    if is_task_lifecycle_stage(task_key, stage):
        return None
    explicit = str(detail_value.get("main_step_id") or detail_value.get("step_id") or "").strip()
    raw = normalize_stage(stage)
    known = {item["id"] for item in flow_for(task_key, run)}
    if explicit in known:
        return explicit
    # 实际事件在运行结果写入前也能关联到可选步骤。
    if task_key == "codex_retry" and raw == "sub2api_sync":
        return "sub2api_sync"
    if raw == "account_status" and task_key in _ACCOUNT_SETUP_TASK_TYPES:
        return "result"
    if raw in known:
        return raw
    item = step_for_raw_stage(task_key, raw, run)
    if item:
        return item["id"]
    aliases = {
        "page": "authenticate", "submit_email": "authenticate", "auth_redirect": "authenticate",
        "oauth": "codex", "phone_check": "phone_verify", "phone_acquire": "phone_verify",
        "phone_otp": "phone_verify", "credential_confirm": "credential", "credential_persist": "credential",
        "change_email": "submit_email", "change_email_begin": "submit_email", "change_email_verify": "submit_email",
        "writeback": "submit_email", "reauth": "login_password", "proxy": "network",
        "mailbox": "email", "email_prepare": "email", "dispatch": "refresh_dispatch",
    }
    mapped = aliases.get(raw)
    if mapped in known:
        return mapped
    if raw == "account_setup":
        if "account_setup_dispatch" in known:
            return "account_setup_dispatch"
        if "set_twofa" in known:
            return "set_twofa"
    if raw == "nested_live_check":
        for candidate in ("refresh_token", "token", "access_token"):
            if candidate in known:
                return candidate
    if raw == "refresh_token" and "token" in known:
        return "token"
    if raw in PASSWORD_COMPLETION_STAGES:
        for candidate in ("password_completion", "set_password"):
            if candidate in known:
                return candidate
    if raw in PASSWORD_RESET_AUTH_STAGES and "authenticate" in known:
        return "authenticate"
    if raw in PASSWORD_RESET_SUB_STAGES and "set_password" in known:
        return "set_password"
    if raw in {"login", "login_password", "login_mfa", "email_otp", "mfa_challenge", "password_reset", "password_reset_otp", "token"}:
        for candidate in ("authenticate", "login_password", "set_password"):
            if candidate in known:
                return candidate
    if raw == "browser" and "set_twofa" in known and "browser" not in known:
        return "set_twofa"
    if raw in {"complete", "interrupted", "cancelling"} and "result" in known:
        return "result"
    return None
