"""批量操作名单预检、请求校验与新批次受理。"""
from __future__ import annotations

import json
import time
from collections.abc import Mapping
from typing import Any

from core.accounts.query import normalize_query, query_schema
from core.storage.operations.bulk_common import BulkError
from core.storage.operations.bulk_execution_work import BulkExecutionWork
from core.bulk_operations.refresh_compatibility import (
    batch_parameters, frozen_refresh_retired, same_selection_parameters,
)

def _catalog():
    from core.bulk_operations import catalog
    return catalog


def _error(code: str, message: str, status=422, **detail):
    return BulkError(code, message, status=status, detail=detail)


def catalog() -> dict:
    data = dict(_catalog().catalog())
    data["query_schema"] = query_schema()
    data.setdefault("limits", {"explicit_ids_max": 10000, "target_limit_max": 100000, "page_size_max": 100})
    return data


def _operation(raw: Any) -> tuple[str, int]:
    if not isinstance(raw, Mapping) or set(raw) - {"key", "version"}:
        raise _error("operation_invalid", "请选择有效的批量操作。")
    key, version = raw.get("key"), raw.get("version", 1)
    if not isinstance(key, str) or isinstance(version, bool) or not isinstance(version, int) or version != 1:
        raise _error("operation_version_unsupported", "批量操作版本不受支持。")
    return key, version


def _id(value: Any, field: str) -> int:
    if isinstance(value, bool) or not str(value or "").isdigit() or not 0 < int(value) <= 9223372036854775807:
        raise _error("parameter_invalid", "目标标识必须为有效正整数。", field=field)
    return int(value)


def _source(raw: Any) -> dict:
    if not isinstance(raw, Mapping):
        raise _error("query_invalid", "请选择账号范围。")
    source = dict(raw)
    kind = source.get("kind")
    if kind == "query":
        if set(source) - {"kind", "query"}:
            raise _error("field_not_supported", "查询来源包含不支持的字段。")
        source["query"] = normalize_query(source.get("query"))
    elif kind == "ids":
        if set(source) - {"kind", "entity", "ids"} or source.get("entity", "account") != "account":
            raise _error("query_invalid", "显式账号来源无效。")
        ids = source.get("ids")
        if not isinstance(ids, list) or not ids or len(ids) > 10000:
            raise _error("query_invalid", "请选择 1 至 10,000 个账号。")
        source["ids"] = list(dict.fromkeys(_id(value, "ids") for value in ids))
    elif kind == "batch_targets":
        if set(source) - {"kind", "batch_id", "selection", "view", "round_id"}:
            raise _error("field_not_supported", "原批账号来源包含不支持的字段。")
        source["batch_id"] = _id(source.get("batch_id"), "batch_id")
        view = source.get("view", "current")
        if view not in {"current", "round"}:
            raise _error("parameter_invalid", "原批来源视图无效。")
        if view == "round":
            source["round_id"] = _id(source.get("round_id"), "round_id")
        elif source.get("round_id") is not None:
            raise _error("parameter_invalid", "当前结果视图不能指定执行轮次。")
        selection = source.get("selection") or {"kind": "all"}
        _validate_result_selection(selection, allow_all=True)
        source["selection"] = selection
    else:
        raise _error("query_invalid", "账号范围来源不受支持。")
    return source


def _validate_result_selection(selection, *, allow_all=False):
    if not isinstance(selection, Mapping):
        raise _error("parameter_invalid", "重跑范围必须为对象。")
    kind = selection.get("kind")
    if kind == "targets":
        if set(selection) - {"kind", "target_ids"}:
            raise _error("field_not_supported", "目标选择包含不支持的字段。")
        ids = selection.get("target_ids")
        if not isinstance(ids, list) or not ids or len(ids) > 10000:
            raise _error("parameter_invalid", "请选择 1 至 10,000 个固定目标。")
        for value in ids:
            _id(value, "target_ids")
    elif kind == "result_filter":
        if set(selection) - {"kind", "states", "reason_codes", "result_filters"}:
            raise _error("field_not_supported", "结果选择包含不支持的字段。")
        allowed = {"failed", "partial_success", "attention_required", "not_executed", "cancelled"}
        states = selection.get("states")
        if not isinstance(states, list) or not states or any(not isinstance(value, str) or value not in allowed for value in states):
            raise _error("parameter_invalid", "只能按终态未成功结果生成重跑范围。")
        reasons = selection.get("reason_codes")
        if reasons is not None and (not isinstance(reasons, list) or len(reasons) > 100
                                   or any(not isinstance(value, str) or len(value) > 200 for value in reasons)):
            raise _error("parameter_invalid", "错误分类必须为原因码数组。")
        result_filters = selection.get("result_filters")
        if result_filters is not None:
            if not isinstance(result_filters, Mapping) or any(not isinstance(k, str) or not isinstance(v, (str, bool, int)) for k, v in result_filters.items()):
                raise _error("parameter_invalid", "功能结果筛选值必须为文本、整数或布尔值。")
        # 受理前复用仓储的字段白名单和长度限制，不生成必定准备失败的轮次。
        from core.storage.operations.bulk_selection_sources import validate_result_filter
        validate_result_filter(selection)
    elif kind != "all" or not allow_all or set(selection) != {"kind"}:
        raise _error("parameter_invalid", "不支持的结果范围。")


def create_selection(payload: dict, request_key: str, *, get_store, wake, logger) -> dict:
    started = time.monotonic()
    get_store().init()
    key, version = _operation(payload.get("operation"))
    parameters = _catalog().normalize_parameters(key, payload.get("parameters") or {})
    raw_source = payload.get("source")
    previous = get_store().find_selection_request(request_key)
    previous_source = ((previous or {}).get("query_spec") or {}).get("source", {})
    # 已受理的原查询即使包含退役条件，也只找回原回执，不重新计算名单。
    if (previous and previous_source.get("kind") == "query"
            and json.dumps(raw_source, sort_keys=True) == json.dumps(previous_source, sort_keys=True)):
        source = previous_source
    else:
        source = _source(raw_source)
        if previous_source.get("kind") == "query":
            previous_source = {**previous_source, "query": normalize_query(previous_source.get("query"))}
    if key == "team_join" and source["kind"] not in {"query", "ids"}:
        raise _error("query_invalid", "Team 名单来源无效。")
    expected = payload.get("expected_config_revision")
    if previous:
        if (previous["action_key"] != key or previous["action_version"] != version
                or not same_selection_parameters(key, payload.get("parameters") or {}, previous["parameters"], parameters)
                or previous_source != source
                or (expected is not None and str(expected) != str(previous["config_revision"]))):
            raise _error("idempotency_conflict", "该幂等键已经用于不同的账号范围或参数。", 409)
        return dict(previous, reused=True)
    settings = _catalog().capture_settings(key, parameters)
    if expected is not None and str(expected) != str(settings["config_revision"]):
        raise _error("config_revision_changed", "执行设置已变化，请重新查看设置。", 409,
                     config_revision=settings["config_revision"], effective_settings=settings.get("effective_settings", {}))
    result = get_store().create_selection(request_key=request_key, source=source,
        operation_key=key, operation_version=version, parameters=settings["parameters"],
        config_revision=settings["config_revision"], config_snapshot=settings["config_snapshot"],
        query_spec=source.get("query") or {})
    wake()
    if not result.get("reused"):
        logger.info("批次名单已受理 selection_id=%s source=%s operation=%s accept_ms=%.1f",
                    result["id"], source["kind"], key, (time.monotonic() - started) * 1000)
    return result


def prepare_selection(item: dict, *, get_store) -> dict:
    """固定指定的批量名单并写入预检回执。"""
    operation_key = item["action_key"]
    if operation_key == "plan_check":
        preflight_options = {"preflight_policy": "plan_check_db_v1"}
    elif operation_key == "team_join":
        from core.teams.selection import preflight_team_targets
        preflight_options = {"preflight": preflight_team_targets, "preflight_identity_only": True}
    else:
        from core.bulk_operations import adapters
        settings = item.get("config_snapshot") or {}

        def preflight(targets, conn: BulkExecutionWork):
            return adapters.preflight_many(targets, operation_key=operation_key, settings=settings, conn=conn)

        preflight_options = {"preflight": preflight, "preflight_identity_only": True}
    from core.storage.operations.bulk_selection_freeze import freeze_account_selection
    return freeze_account_selection(
        item["id"], repository=get_store(),
        owner_id=item.get("owner_id"), fence=item.get("fence"), **preflight_options,
    )


def create_batch(payload: dict, request_key: str, *, get_store, wake) -> dict:
    key, _version = _operation(payload.get("operation"))
    if key == "team_join":
        raise _error("team_join_endpoint_required", "请从 Team 发起加入。")
    parameters = _catalog().normalize_parameters(key, payload.get("parameters") or {})
    revision = payload.get("selection_revision")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        raise _error("parameter_invalid", "请提供有效的名单修订。", field="selection_revision")
    execution = payload.get("execution") or {}
    if not isinstance(execution, Mapping) or set(execution) - {"max_concurrency", "start_paused"}:
        raise _error("parameter_invalid", "批次执行设置无效。")
    start_paused = execution.get("start_paused", False)
    if not isinstance(start_paused, bool):
        raise _error("parameter_invalid", "创建后暂停必须为布尔值。", field="execution.start_paused")
    maximum = execution.get("max_concurrency", 1)
    if isinstance(maximum, bool) or not isinstance(maximum, int) or not 1 <= maximum <= 128:
        raise _error("parameter_invalid", "本批并发上限必须为 1 至 128 的整数。")
    name = payload.get("name") or ""
    if not isinstance(name, str) or len(name.strip()) > 120:
        raise _error("parameter_invalid", "批次名称不能超过 120 字符。", field="name")
    selection_id = _id(payload.get("selection_id"), "selection_id")
    selection = get_store().get_selection(selection_id, limit=1)
    if (frozen_refresh_retired(key, selection.get("config_snapshot") or {})
            and selection.get("status") != "consumed"):
        raise _error("refresh_protocol_snapshot_retired", "名单包含已退役的刷新协议，请重新预览。", 409)
    parameters = batch_parameters(key, payload.get("parameters") or {}, parameters, selection)
    # 仓储先核验原请求身份；已受理重发不得因当前配置变化破坏幂等回执。
    result = get_store().create_batch(request_key=request_key,
        selection_id=selection_id,
        selection_revision=revision, operation_key=key,
        parameters=parameters, config_revision=str(payload.get("expected_config_revision") or ""),
        name=name.strip() or f"{_catalog().OPERATIONS[key]}批量任务", max_concurrency=maximum,
        start_paused=start_paused)
    wake()
    return result
