#!/usr/bin/env python3
"""ACCOUNT_AUTH_PROFILE_MODE 两选项兼容模拟预检、原子来源恢复、嵌套任务核对与重升工具。"""
from __future__ import annotations

import argparse
from dataclasses import replace
import json
from pathlib import Path
import sys
from typing import Any

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from config import env_loader, runtime, schema, schema_resolution, schema_validation  # noqa: E402
from tools.maintenance._auth_profile_mode_ops import (  # noqa: E402
    LEGACY_OPTIONS,
    RESTORE_TARGETS,
    REUPGRADE_TARGETS,
    TARGET_KEY,
    apply_mode_change_atomically,
    current_mode_state,
    scan_device_profile_tasks,
)


def legacy_strict_precheck(*, env_values: dict[str, str] | None = None, check_tasks: bool = False) -> dict[str, Any]:
    """用当前 schema 替换 ACCOUNT_AUTH_PROFILE_MODE 为两选项模拟严格校验（不替代旧版实际 checkout 预检）。"""
    if env_values is None:
        if not runtime.has_pinned_values():
            runtime.load_values(force=True)
        values = schema_resolution._environment_values()
    else:
        values = dict(env_values)

    current_field = schema.CONFIG_SCHEMA[TARGET_KEY]
    legacy_options = tuple(opt for opt in current_field.options if opt.value in LEGACY_OPTIONS)
    legacy_field = replace(current_field, options=legacy_options, default="current")
    database = env_values is None and runtime.database_enabled()

    resolutions: dict[str, Any] = {}
    errors: dict[str, str] = {}
    for field in schema.CONFIG_SCHEMA.fields:
        target = legacy_field if field.key == TARGET_KEY else field
        try:
            res = schema.resolve_field(target, values, strict=True)
            if database and res.source == "env" and not runtime.is_bootstrap_key(target.key):
                res = schema.ConfigResolution(res.value, "database", res.source_key, res.configured, res.invalid)
            resolutions[field.key] = res
        except (TypeError, ValueError) as exc:
            errors[field.key] = str(exc)
    if not errors:
        errors.update(schema_validation._cross_field_errors({k: r.value for k, r in resolutions.items()}))

    task_report = scan_device_profile_tasks() if check_tasks else {
        "status": "not_checked", "active_tasks": [], "frozen_tasks": [], "unknown_status_tasks": [],
    }
    task_scan_failed = check_tasks and str(task_report["status"]).startswith("unavailable:")
    active_blocked = (
        bool(task_report["active_tasks"])
        or bool(task_report.get("unknown_status_tasks"))
        or task_scan_failed
    )
    mode_res = resolutions.get(TARGET_KEY)
    return {
        "precheck_scope": "simulated_two_option_mode",
        "strict_ok": not errors,
        "ready_for_rollback": (not errors) and (not active_blocked),
        "errors": errors,
        "legacy_mode_value": mode_res.value if mode_res is not None else None,
        "legacy_mode_source": mode_res.source if mode_res is not None else None,
        "legacy_mode_configured": bool(mode_res.configured) if mode_res is not None else None,
        "task_scan": task_report,
    }


def inspect_auth_profile_mode(*, check_tasks: bool = True) -> dict[str, Any]:
    """只读采集当前配置状态、两选项兼容模拟结果与受影响任务清单。"""
    return {**current_mode_state(), "legacy_precheck": legacy_strict_precheck(check_tasks=check_tasks)}


def restore_auth_profile_mode(*, target: str, expected_revision: int | None = None, apply: bool = False) -> dict[str, Any]:
    """回退前在统一事务锁内恢复兼容覆盖或无覆盖默认态，并复验两选项严格模拟预检。"""
    normalized = str(target or "").strip().lower()
    if normalized not in RESTORE_TARGETS:
        raise ValueError(f"不支持的回退目标: {target}")

    before = current_mode_state()
    if not apply:
        if expected_revision is not None and before["persisted_db_revision"] != expected_revision:
            return {
                "ok": False, "applied": False, "reason": "revision_conflict",
                "expected_revision": expected_revision, "actual_revision": before["persisted_db_revision"],
                "state": before,
            }
        candidate_env = schema_resolution._environment_values()
        candidate_env[TARGET_KEY] = "" if normalized == "default" else normalized
        return {
            "ok": True, "applied": False, "target": normalized, "before": before,
            "legacy_precheck": legacy_strict_precheck(env_values=candidate_env, check_tasks=False),
        }

    res = apply_mode_change_atomically(target=normalized, expected_revision=expected_revision)
    if not res.get("ok"):
        return {**res, "state": current_mode_state()}

    after = current_mode_state()
    precheck = legacy_strict_precheck(check_tasks=False)
    return {
        "ok": bool(precheck["strict_ok"]),
        "applied": True, "target": normalized, "before": before, "after": after,
        "persisted_db_revision": res.get("persisted_db_revision"), "legacy_precheck": precheck,
    }


def reupgrade_auth_profile_mode(
    *,
    target: str = "device_profile",
    expected_revision: int | None = None,
    expected_value: str | None = None,
    expected_source: str | None = None,
    allow_unrelated_revision_drift: bool = False,
    apply: bool = False,
) -> dict[str, Any]:
    """重升时在同一事务内核对值/来源冲突与版本漂移，无冲突后原子恢复该键并保留其他变更。"""
    normalized = str(target or "").strip().lower()
    if normalized not in REUPGRADE_TARGETS:
        raise ValueError(f"不支持的重升目标: {target}")

    before = current_mode_state()
    if not apply:
        if expected_value is not None and before["configured_value"] != expected_value:
            return {
                "ok": False, "applied": False, "reason": "config_conflict", "conflict_field": "value",
                "expected": expected_value, "actual": before["configured_value"], "before": before,
            }
        if expected_source is not None and before["configured_source"] != expected_source:
            return {
                "ok": False, "applied": False, "reason": "config_conflict", "conflict_field": "source",
                "expected": expected_source, "actual": before["configured_source"], "before": before,
            }
        if (
            expected_revision is not None
            and before["persisted_db_revision"] != expected_revision
            and not allow_unrelated_revision_drift
        ):
            return {
                "ok": False, "applied": False, "reason": "revision_conflict",
                "expected_revision": expected_revision, "actual_revision": before["persisted_db_revision"],
                "before": before,
            }
        return {"ok": True, "applied": False, "target": normalized, "before": before}

    res = apply_mode_change_atomically(
        target=normalized,
        expected_revision=expected_revision,
        expected_value=expected_value,
        expected_source=expected_source,
        allow_unrelated_revision_drift=allow_unrelated_revision_drift,
    )
    if not res.get("ok"):
        return {**res, "before": before, "after": current_mode_state()}
    return {
        "ok": True, "applied": True, "target": normalized, "before": before,
        "after": current_mode_state(), "persisted_db_revision": res.get("persisted_db_revision"),
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="ACCOUNT_AUTH_PROFILE_MODE 兼容预检、原子恢复与重升核对")
    sub = parser.add_subparsers(dest="command", required=True)
    p_inspect = sub.add_parser("inspect", help="只读查看配置来源、版本与受影响任务")
    p_inspect.add_argument("--no-check-tasks", action="store_true", help="跳过操作任务表扫描")
    p_pre = sub.add_parser("precheck", help="执行两选项兼容模拟严格加载预检并核对任务")
    p_pre.add_argument("--check-tasks", action="store_true", help="同时核对不存在活跃 device_profile 任务")
    p_res = sub.add_parser("restore", help="原子恢复兼容覆盖值或恢复无覆盖默认态")
    p_res.add_argument("--to", choices=RESTORE_TARGETS, required=True, help="恢复目标")
    p_res.add_argument("--expected-revision", type=int, default=None, help="期望配置库版本（事务内校验）")
    p_res.add_argument("--apply", action="store_true", help="实际执行配置恢复并重载")
    p_re = sub.add_parser("reupgrade", help="重新升级后冲突核对与原子恢复设置")
    p_re.add_argument("--target", choices=REUPGRADE_TARGETS, default="device_profile", help="重升后预期状态")
    p_re.add_argument("--expected-revision", type=int, default=None, help="期望配置库版本")
    p_re.add_argument("--expected-value", default=None, help="回退前记录的预期有效值")
    p_re.add_argument("--expected-source", default=None, help="回退前记录的预期来源")
    p_re.add_argument("--allow-unrelated-revision-drift", action="store_true", help="仅其他键变更导致版本递增时允许继续")
    p_re.add_argument("--apply", action="store_true", help="实际执行重升恢复并重载")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    env_loader.ensure_loaded()
    if args.command == "inspect":
        result = inspect_auth_profile_mode(check_tasks=not args.no_check_tasks)
        ok = True
    elif args.command == "precheck":
        result = legacy_strict_precheck(check_tasks=bool(args.check_tasks))
        ok = bool(result["ready_for_rollback"])
    elif args.command == "restore":
        result = restore_auth_profile_mode(
            target=args.to, expected_revision=args.expected_revision, apply=bool(args.apply),
        )
        ok = bool(result["ok"])
    else:
        result = reupgrade_auth_profile_mode(
            target=args.target, expected_revision=args.expected_revision,
            expected_value=args.expected_value, expected_source=args.expected_source,
            allow_unrelated_revision_drift=bool(args.allow_unrelated_revision_drift),
            apply=bool(args.apply),
        )
        ok = bool(result["ok"])
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
