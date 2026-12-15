"""ACCOUNT_AUTH_PROFILE_MODE 状态 读取、任务扫描与无覆盖原子清除辅助。"""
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


def _extract_device_profile_snapshots(detail: dict[str, Any]) -> list[str]:
    found: list[str] = []
    data = detail.get("data")
    snap = data.get("config_snapshot") if isinstance(data, dict) else None
    if isinstance(snap, dict) and str(snap.get("auth_profile_mode") or "").strip().lower() == "device_profile":
        found.append("task.data.config_snapshot")
    for run in detail.get("runs") or ():
        if not isinstance(run, dict):
            continue
        run_data = run.get("data")
        run_snap = run_data.get("config_snapshot") if isinstance(run_data, dict) else None
        if isinstance(run_snap, dict) and str(run_snap.get("auth_profile_mode") or "").strip().lower() == "device_profile":
            rid = int(run["id"]) if run.get("id") else 0
            found.append(f"run:{rid}" if rid else "run")
    return found


def scan_device_profile_tasks() -> dict[str, Any]:
    """只读扫描含 device_profile 冻结快照的任务，区分活跃阻塞项与待隔离终态项。"""
    if not configuration_identity.configured():
        return {"status": "skipped_no_database", "active_tasks": [], "frozen_tasks": []}
    active_tasks: list[dict[str, Any]] = []
    frozen_tasks: list[dict[str, Any]] = []
    seen_ids: set[int] = set()
    page = 1
    try:
        while True:
            listed = operation_store.list_tasks(page=page, page_size=200, include_facets=False)
            items = listed.get("items") or []
            if not items:
                break
            for item in items:
                tid = int(item.get("id") or 0)
                if tid <= 0 or tid in seen_ids:
                    continue
                seen_ids.add(tid)
                detail = operation_store.get_task(tid, include_events=False) or item
                locations = _extract_device_profile_snapshots(detail)
                if not locations:
                    continue
                status = str(detail.get("status") or item.get("status") or "").strip().lower()
                runs = detail.get("runs") or ()
                is_active = status in store_policy.ACTIVE_RUN_STATUSES or any(
                    str(run.get("status") or "").strip().lower() in store_policy.ACTIVE_RUN_STATUSES
                    for run in runs if isinstance(run, dict)
                )
                entry = {
                    "task_id": tid,
                    "task_type": str(detail.get("task_type") or item.get("task_type") or ""),
                    "status": status,
                    "locations": locations,
                }
                (active_tasks if is_active else frozen_tasks).append(entry)
            if len(seen_ids) >= int(listed.get("total") or 0) or len(items) < 200:
                break
            page += 1
    except Exception as exc:
        return {"status": f"unavailable:{type(exc).__name__}", "active_tasks": [], "frozen_tasks": []}
    return {"status": "checked", "active_tasks": active_tasks, "frozen_tasks": frozen_tasks}


def clear_mode_override_atomically(*, expected_revision: int | None) -> dict[str, Any]:
    """以与 update_config 相同的锁序和原子回滚清除显式覆盖值（置空串恢复 default）。"""
    path = env_loader.env_path()
    with config_editor._CONFIG_WRITE_LOCK, env_loader.env_file_lock(), config_package._RELOAD_LOCK:
        schema.non_sensitive_snapshot()
        old_configuration = config_package.capture_reload_state()
        old_exists = path.exists()
        old_bytes = path.read_bytes() if old_exists else None
        old_environment = dict(os.environ)
        environment_expected = dict(os.environ)
        persisted_db_revision = None
        try:
            env_loader.load_env(override=True)
            environment_expected = dict(os.environ)
            with config_package.deferred_publication() as publication, runtime.persistence_transaction() as batch:
                env_loader.load_env(override=True)
                environment_expected = dict(os.environ)
                if expected_revision is not None:
                    current_rev = runtime.persistence_revision(batch) if batch is not None else None
                    if current_rev != expected_revision:
                        return {
                            "ok": False, "applied": False, "reason": "revision_conflict",
                            "expected_revision": expected_revision, "actual_revision": current_rev,
                        }
                candidate_env = dict(os.environ)
                candidate_env[TARGET_KEY] = ""
                schema.build_non_sensitive_snapshot(candidate_env, strict=True)
                database_active = runtime.database_enabled()
                written = runtime.write_persisted_values({TARGET_KEY: ""})
                environment_expected = dict(os.environ)
                config_package.reload_all()
                environment_expected = dict(os.environ)
                if database_active and batch is not None:
                    persisted_db_revision = runtime.persistence_revision(batch)
                    publication["db_revision"] = persisted_db_revision
        except BaseException:
            if old_exists:
                path.write_bytes(old_bytes or b"")
            elif path.exists():
                path.unlink()
            env_loader.restore_environment(old_environment, environment_expected)
            config_package.restore_reload_state(old_configuration)
            raise
        return {"ok": True, "applied": True, "written": written, "persisted_db_revision": persisted_db_revision}
