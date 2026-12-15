"""ACCOUNT_AUTH_PROFILE_MODE 状态读取、嵌套任务扫描与全路径原子变更辅助。"""
from __future__ import annotations

import os
from typing import Any

import config as config_package
from config import env_loader, runtime, schema
from core.storage import configuration_identity, runtime_config as runtime_config_store
from core.storage.operations import policy as store_policy, store as operation_store
from webui import config_editor

TARGET_KEY = "ACCOUNT_AUTH_PROFILE_MODE"
LEGACY_OPTIONS = ("current", "account_stable")
RESTORE_TARGETS = ("current", "account_stable", "default")
REUPGRADE_TARGETS = ("device_profile", "default", "current", "account_stable")
_MAX_SCAN_DEPTH = 8
_KNOWN_TERMINAL_STATUSES = frozenset({
    "success", "partial_success", "failed", "stopped", "cancelled",
    "interrupted", "deactivated", "unsupported", "attention_required", "skipped",
})


class _ConflictAbort(Exception):
    """事务内检测到版本或配置冲突时中止提交并触发回滚，不写入数据库。"""

    def __init__(self, payload: dict[str, Any]):
        self.payload = payload
        super().__init__(str(payload.get("reason") or "conflict"))


def persistence_state() -> tuple[bool, int | None]:
    if runtime.database_enabled():
        if configuration_identity.configured():
            return True, int(runtime_config_store.current_revision())
        with runtime.persistence_transaction() as batch:
            rev = int(runtime.persistence_revision(batch)) if batch is not None else None
        return True, rev
    if configuration_identity.configured():
        try:
            active = bool(runtime_config_store.is_active())
            rev = int(runtime_config_store.current_revision()) if active else 0
            return active, rev
        except Exception:
            return False, None
    return False, None


def current_mode_state() -> dict[str, Any]:
    if not runtime.has_pinned_values():
        runtime.load_values(force=True)
    published = schema.non_sensitive_snapshot()
    resolution = schema.resolve_config()[TARGET_KEY]
    db_active, rev = persistence_state()
    return {
        "published_value": published.get(TARGET_KEY),
        "published_source": published.sources.get(TARGET_KEY, "default"),
        "published_local_revision": published.revision,
        "configured_value": resolution.value,
        "configured_source": resolution.source,
        "configured": bool(resolution.configured),
        "database_active": db_active,
        "persisted_db_revision": rev,
    }


def _walk_snapshot_mode(value: Any, prefix: str, out: list[str], *, depth: int = 0) -> None:
    if depth > _MAX_SCAN_DEPTH:
        return
    if isinstance(value, dict):
        raw_mode = value.get("auth_profile_mode")
        if isinstance(raw_mode, str) and raw_mode.strip().lower() == "device_profile":
            out.append(f"{prefix}.auth_profile_mode")
        for key, nested in value.items():
            if key != "auth_profile_mode" and isinstance(nested, (dict, list)):
                _walk_snapshot_mode(nested, f"{prefix}.{key}", out, depth=depth + 1)
    elif isinstance(value, list):
        for idx, item in enumerate(value):
            if isinstance(item, (dict, list)):
                _walk_snapshot_mode(item, f"{prefix}[{idx}]", out, depth=depth + 1)


def _extract_device_profile_locations(detail: Any) -> list[str] | None:
    """严格核验任务与 Run 结构；异常结构返回 None 以便扫描保持 fail-closed。"""
    if not isinstance(detail, dict):
        return None
    runs = detail.get("runs")
    if not isinstance(runs, list):
        return None
    data = detail.get("data")
    if data is not None and not isinstance(data, dict):
        return None
    found: list[str] = []
    if isinstance(data, dict):
        for key in ("config_snapshot", "child_execution"):
            node = data.get(key)
            if node is not None and not isinstance(node, dict):
                return None
            if isinstance(node, dict):
                _walk_snapshot_mode(node, f"task.data.{key}", found)
    for run in runs:
        if not isinstance(run, dict):
            return None
        run_data = run.get("data")
        if run_data is not None and not isinstance(run_data, dict):
            return None
        if isinstance(run_data, dict):
            rid = run.get("id")
            label = f"run:{rid}" if isinstance(rid, int) and not isinstance(rid, bool) and rid > 0 else "run"
            for key in ("config_snapshot", "child_execution"):
                node = run_data.get(key)
                if node is not None and not isinstance(node, dict):
                    return None
                if isinstance(node, dict):
                    _walk_snapshot_mode(node, f"{label}.data.{key}", found)
    return found


def scan_device_profile_tasks() -> dict[str, Any]:
    """只读扫描含 device_profile 顶层或嵌套冻结快照的任务；任何读取异常均 fail-closed。"""
    if not configuration_identity.configured():
        return {"status": "skipped_no_database", "active_tasks": [], "frozen_tasks": [], "unknown_status_tasks": []}
    active_tasks: list[dict[str, Any]] = []
    frozen_tasks: list[dict[str, Any]] = []
    unknown_status_tasks: list[dict[str, Any]] = []
    unreadable_task_ids: list[int] = []
    seen_ids: set[int] = set()
    page = 1
    truncated = False
    try:
        while True:
            listed = operation_store.list_tasks(page=page, page_size=200, include_facets=False)
            if (
                not isinstance(listed, dict)
                or listed.get("ok") is not True
                or not isinstance(listed.get("items"), list)
                or type(listed.get("total")) is not int
                or listed.get("total") < 0
            ):
                return {
                    "status": "unavailable:task_list_invalid",
                    "active_tasks": [], "frozen_tasks": [], "unknown_status_tasks": [],
                }
            items = listed["items"]
            total = listed["total"]
            if not items:
                if len(seen_ids) < total:
                    truncated = True
                break
            for item in items:
                tid = item.get("id") if isinstance(item, dict) else None
                if type(tid) is not int or tid <= 0:
                    return {
                        "status": "unavailable:task_item_invalid",
                        "active_tasks": [], "frozen_tasks": [], "unknown_status_tasks": [],
                    }
                if tid in seen_ids:
                    continue
                seen_ids.add(tid)
                detail = operation_store.get_task(tid, include_events=False)
                locations = _extract_device_profile_locations(detail)
                if locations is None:
                    unreadable_task_ids.append(tid)
                    continue
                if not locations:
                    continue
                raw_status = detail.get("status")
                status = raw_status.strip().lower() if isinstance(raw_status, str) else ""
                run_statuses = [str(run.get("status") or "").strip().lower() for run in detail["runs"]]
                all_statuses = [status, *run_statuses]
                entry = {
                    "task_id": tid,
                    "task_type": str(detail.get("task_type") or item.get("task_type") or ""),
                    "status": status,
                    "locations": locations,
                }
                if any(s in store_policy.ACTIVE_RUN_STATUSES for s in all_statuses):
                    active_tasks.append(entry)
                elif not status or any(not s or s not in _KNOWN_TERMINAL_STATUSES for s in all_statuses):
                    entry["unknown_statuses"] = [s for s in all_statuses if not s or s not in _KNOWN_TERMINAL_STATUSES]
                    unknown_status_tasks.append(entry)
                else:
                    frozen_tasks.append(entry)
            if len(seen_ids) >= total:
                break
            if len(items) < 200:
                truncated = True
                break
            page += 1
    except Exception as exc:
        return {
            "status": f"unavailable:{type(exc).__name__}",
            "active_tasks": [], "frozen_tasks": [], "unknown_status_tasks": [],
        }
    if truncated:
        return {
            "status": "unavailable:task_list_truncated",
            "active_tasks": active_tasks, "frozen_tasks": frozen_tasks,
            "unknown_status_tasks": unknown_status_tasks,
        }
    if unreadable_task_ids:
        return {
            "status": "unavailable:task_detail_unreadable",
            "unreadable_task_ids": unreadable_task_ids,
            "active_tasks": active_tasks, "frozen_tasks": frozen_tasks,
            "unknown_status_tasks": unknown_status_tasks,
        }
    return {
        "status": "checked",
        "active_tasks": active_tasks,
        "frozen_tasks": frozen_tasks,
        "unknown_status_tasks": unknown_status_tasks,
    }


def apply_mode_change_atomically(
    *,
    target: str,
    expected_revision: int | None = None,
    expected_value: str | None = None,
    expected_source: str | None = None,
    allow_unrelated_revision_drift: bool = False,
) -> dict[str, Any]:
    """在同一跨进程文件/配置事务锁内完成值/来源/版本核对、持久化写入与重载发布。"""
    normalized = str(target or "").strip().lower()
    if normalized not in set(RESTORE_TARGETS) | set(REUPGRADE_TARGETS):
        raise ValueError(f"不支持的模式目标: {target}")

    path = env_loader.env_path()
    with config_editor._CONFIG_WRITE_LOCK, env_loader.env_file_lock(), config_package._RELOAD_LOCK:
        schema.non_sensitive_snapshot()
        old_configuration = config_package.capture_reload_state()
        old_exists = path.exists()
        old_bytes = path.read_bytes() if old_exists else None
        old_environment = dict(os.environ)
        environment_expected = dict(os.environ)
        persisted_db_revision: int | None = None
        try:
            env_loader.load_env(override=True)
            environment_expected = dict(os.environ)
            with config_package.deferred_publication() as publication, runtime.persistence_transaction() as batch:
                env_loader.load_env(override=True)
                environment_expected = dict(os.environ)
                locked_res = schema.resolve_config()[TARGET_KEY]
                locked_rev = int(runtime.persistence_revision(batch)) if batch is not None else None
                if expected_value is not None and locked_res.value != expected_value:
                    raise _ConflictAbort({
                        "ok": False, "applied": False, "reason": "config_conflict",
                        "conflict_field": "value", "expected": expected_value,
                        "actual": locked_res.value, "actual_revision": locked_rev,
                    })
                if expected_source is not None and locked_res.source != expected_source:
                    raise _ConflictAbort({
                        "ok": False, "applied": False, "reason": "config_conflict",
                        "conflict_field": "source", "expected": expected_source,
                        "actual": locked_res.source, "actual_revision": locked_rev,
                    })
                if (
                    expected_revision is not None
                    and locked_rev != expected_revision
                    and not allow_unrelated_revision_drift
                ):
                    raise _ConflictAbort({
                        "ok": False, "applied": False, "reason": "revision_conflict",
                        "expected_revision": expected_revision, "actual_revision": locked_rev,
                    })

                if normalized == "default":
                    persisted_val = ""
                else:
                    persisted_val = str(schema.validate_config_updates({TARGET_KEY: normalized})[TARGET_KEY])
                candidate_env = dict(os.environ)
                candidate_env[TARGET_KEY] = persisted_val
                schema.build_non_sensitive_snapshot(candidate_env, strict=True)
                database_active = runtime.database_enabled()
                written = runtime.write_persisted_values({TARGET_KEY: persisted_val})
                environment_expected = dict(os.environ)
                config_package.reload_all()
                environment_expected = dict(os.environ)
                if database_active and batch is not None:
                    persisted_db_revision = int(runtime.persistence_revision(batch))
                    publication["db_revision"] = persisted_db_revision
        except _ConflictAbort as abort:
            if old_exists:
                path.write_bytes(old_bytes or b"")
            elif path.exists():
                path.unlink()
            env_loader.restore_environment(old_environment, environment_expected)
            config_package.restore_reload_state(old_configuration)
            return abort.payload
        except BaseException:
            if old_exists:
                path.write_bytes(old_bytes or b"")
            elif path.exists():
                path.unlink()
            env_loader.restore_environment(old_environment, environment_expected)
            config_package.restore_reload_state(old_configuration)
            raise
        return {"ok": True, "applied": True, "written": written, "persisted_db_revision": persisted_db_revision}
