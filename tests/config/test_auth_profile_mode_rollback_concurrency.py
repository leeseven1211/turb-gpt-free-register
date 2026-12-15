"""P2 #1/#2 专项回归：offline_editor 内存交错替身、嵌套 child_execution 扫描与异常输入边界。

注意：本文件并发冲突用例使用 offline_editor 的内存 before_submission 替身；
真实 PostgreSQL 隔离 schema 多连接锁等待与回滚验证位于 tests/config/test_auth_profile_mode_rollback_pg.py。
"""
from __future__ import annotations

import os
from unittest.mock import patch

import config as config_package
from config import runtime
from core.storage import configuration_identity
from core.storage.operations import runtime as runtime_ops, store as operation_store
from tests.operations.support_operation_store import OperationStoreFixture
from tests.storage_support.runtime_config_editor import offline_editor
from tools.maintenance._auth_profile_mode_ops import scan_device_profile_tasks
from tools.maintenance.auth_profile_mode_rollback import (
    legacy_strict_precheck,
    restore_auth_profile_mode,
    reupgrade_auth_profile_mode,
)


def _fire_concurrent_after_read(repository, concurrent_updates: dict[str, str]):
    """在 read 阶段之后的写事务进入时注入一次性并发提交，确定性复现检查后交错。"""
    calls = {"n": 0}
    original = repository.before_submission

    def hook():
        calls["n"] += 1
        if calls["n"] == 2:
            repository.write_values(concurrent_updates)
        if callable(original):
            original()

    repository.before_submission = hook


def test_atomic_transaction_blocks_concurrent_restore_and_reupgrade_conflicts():
    # 1) restore 在检查预期版本之后遭遇并发提交 -> 必须在同一事务锁内拦截并保留并发结果
    with offline_editor('WEBUI_AUTH_CODE="code"\n', {
        "ACCOUNT_AUTH_PROFILE_MODE": "device_profile",
        "ACCOUNT_PLAN_CHECK_WORKERS": "6",
        "CONCURRENCY_POLICY_REVISION": "1",
    }) as (_, repository):
        runtime.load_values(force=True)
        config_package.reload_all()
        expected_rev = repository.revision  # 1
        _fire_concurrent_after_read(repository, {"ACCOUNT_AUTH_PROFILE_MODE": "account_stable"})

        res = restore_auth_profile_mode(target="current", expected_revision=expected_rev, apply=True)
        assert res["ok"] is False and res["reason"] == "revision_conflict"
        assert res["expected_revision"] == expected_rev
        assert res["actual_revision"] == expected_rev + 1
        assert repository.values["ACCOUNT_AUTH_PROFILE_MODE"] == "account_stable"
        assert repository.revision == expected_rev + 1

    # 2) reupgrade(device_profile, allow_unrelated_revision_drift=True) 遭遇并发修改该键 -> 事务内 config_conflict 拒写
    with offline_editor('WEBUI_AUTH_CODE="code"\n', {
        "ACCOUNT_AUTH_PROFILE_MODE": "current",
        "ACCOUNT_PLAN_CHECK_WORKERS": "6",
        "CONCURRENCY_POLICY_REVISION": "1",
    }) as (_, repository):
        runtime.load_values(force=True)
        config_package.reload_all()
        expected_rev = repository.revision
        _fire_concurrent_after_read(repository, {"ACCOUNT_AUTH_PROFILE_MODE": "account_stable"})

        res = reupgrade_auth_profile_mode(
            target="device_profile",
            expected_revision=expected_rev,
            expected_value="current",
            expected_source="database",
            allow_unrelated_revision_drift=True,
            apply=True,
        )
        assert res["ok"] is False and res["reason"] == "config_conflict"
        assert repository.values["ACCOUNT_AUTH_PROFILE_MODE"] == "account_stable"

    # 3) reupgrade(default, allow_unrelated_revision_drift=True) 同样在事务内拦截人工修改冲突
    with offline_editor('WEBUI_AUTH_CODE="code"\n', {
        "ACCOUNT_AUTH_PROFILE_MODE": "current",
        "ACCOUNT_PLAN_CHECK_WORKERS": "6",
        "CONCURRENCY_POLICY_REVISION": "1",
    }) as (_, repository):
        runtime.load_values(force=True)
        config_package.reload_all()
        _fire_concurrent_after_read(repository, {"ACCOUNT_AUTH_PROFILE_MODE": "account_stable"})

        res = reupgrade_auth_profile_mode(
            target="default",
            expected_value="current",
            expected_source="database",
            allow_unrelated_revision_drift=True,
            apply=True,
        )
        assert res["ok"] is False and res["reason"] == "config_conflict"
        assert repository.values["ACCOUNT_AUTH_PROFILE_MODE"] == "account_stable"

    # 4) 仅无关配置在检查后并发写入且允许漂移时，reupgrade 原子成功并保留该无关变更
    with offline_editor('WEBUI_AUTH_CODE="code"\n', {
        "ACCOUNT_AUTH_PROFILE_MODE": "current",
        "ACCOUNT_PLAN_CHECK_WORKERS": "6",
        "CONCURRENCY_POLICY_REVISION": "1",
    }) as (_, repository):
        runtime.load_values(force=True)
        config_package.reload_all()
        _fire_concurrent_after_read(repository, {"ACCOUNT_PLAN_CHECK_WORKERS": "11"})

        res = reupgrade_auth_profile_mode(
            target="device_profile",
            expected_revision=1,
            expected_value="current",
            expected_source="database",
            allow_unrelated_revision_drift=True,
            apply=True,
        )
        assert res["ok"] is True and res["applied"] is True
        assert repository.values["ACCOUNT_AUTH_PROFILE_MODE"] == "device_profile"
        assert repository.values["ACCOUNT_PLAN_CHECK_WORKERS"] == "11"


class NestedSnapshotAndFailClosedScanTests(OperationStoreFixture):
    def test_detects_nested_child_execution_and_reports_simulated_precheck_scope(self):
        # 构造真实批量 account_completion 形状：顶层 config_snapshot 无 auth_profile_mode，仅嵌套在 child_execution
        bulk_completion_snapshot = {
            "bulk_execution_frozen": True,
            "config_snapshot_revision": "r12",
            "child_execution": {
                "refresh_at": {"auth_profile_mode": "device_profile", "at_refresh_driver": "protocol"},
                "plan_check": {"auth_profile_mode": "device_profile", "auto_refresh_at_enabled": True},
                "codex": {"driver": "protocol"},
            },
        }
        t_bulk = runtime_ops.create_runtime_task(
            task_type="account_completion",
            account_id=201,
            email="nested-bulk@example.test",
            data={"config_snapshot": bulk_completion_snapshot},
        )
        with patch.object(runtime, "load_values", return_value=None), patch.dict(
            os.environ, {"PYTHON_DOTENV_DISABLED": "1", "ACCOUNT_AUTH_PROFILE_MODE": "current"},
        ):
            blocked = legacy_strict_precheck(check_tasks=True)
            assert blocked["precheck_scope"] == "simulated_two_option_mode"
            assert blocked["strict_ok"] is True
            assert blocked["ready_for_rollback"] is False
            active = blocked["task_scan"]["active_tasks"]
            assert [item["task_id"] for item in active] == [t_bulk["id"]]
            joined = " ".join(active[0]["locations"])
            assert "child_execution.refresh_at.auth_profile_mode" in joined
            assert "child_execution.plan_check.auth_profile_mode" in joined

            runtime_ops.finish_run(t_bulk["run"]["id"], status="success", message="completed")
            unblocked = legacy_strict_precheck(check_tasks=True)
            assert unblocked["ready_for_rollback"] is True
            assert unblocked["task_scan"]["active_tasks"] == []
            assert [item["task_id"] for item in unblocked["task_scan"]["frozen_tasks"]] == [t_bulk["id"]]

    def test_scan_fails_closed_on_malformed_or_missing_task_reads(self):
        with (
            patch.object(configuration_identity, "configured", return_value=True),
            patch.object(runtime, "load_values", return_value=None),
            patch.dict(os.environ, {"PYTHON_DOTENV_DISABLED": "1", "ACCOUNT_AUTH_PROFILE_MODE": "current"}),
        ):
            for bad_list in (
                None,
                {"ok": False, "items": [], "total": 0},
                {"ok": True, "items": "not-a-list", "total": 0},
                {"ok": True, "items": [{"id": 0}], "total": 1},
            ):
                with patch.object(operation_store, "list_tasks", return_value=bad_list):
                    res = legacy_strict_precheck(check_tasks=True)
                    assert res["task_scan"]["status"].startswith("unavailable:")
                    assert res["ready_for_rollback"] is False

            with (
                patch.object(operation_store, "list_tasks", return_value={"ok": True, "items": [{"id": 77, "status": "queued"}], "total": 1}),
                patch.object(operation_store, "get_task", side_effect=[None, {"id": 77}, {"id": 77, "runs": [], "data": "corrupt"}]),
            ):
                for _ in range(3):
                    report = scan_device_profile_tasks()
                    assert report["status"] == "unavailable:task_detail_unreadable"
                    assert report["unreadable_task_ids"] == [77]

            # 非阻断防御边界 1：空分页但 total 未读完 / 首屏截断，不得返回 checked
            for truncated_list in (
                {"ok": True, "items": [], "total": 3},
                {"ok": True, "items": [{"id": 88, "status": "success"}], "total": 3},
            ):
                with (
                    patch.object(operation_store, "list_tasks", return_value=truncated_list),
                    patch.object(operation_store, "get_task", return_value={
                        "id": 88, "status": "success", "data": {}, "runs": [],
                    }),
                ):
                    res = legacy_strict_precheck(check_tasks=True)
                    assert res["task_scan"]["status"] == "unavailable:task_list_truncated"
                    assert res["ready_for_rollback"] is False

            # 非阻断防御边界 2：携带新模式但任务/Run 状态缺失或未知时，保留在 unknown_status_tasks 且阻断放行
            for bad_task_status, bad_run_status in (("", "success"), ("mystery_state", "success"), ("success", "unknown_run")):
                detail = {
                    "id": 99,
                    "task_type": "live_check",
                    "status": bad_task_status,
                    "data": {"config_snapshot": {"auth_profile_mode": "device_profile"}},
                    "runs": [{"id": 901, "status": bad_run_status, "data": {}}],
                }
                with (
                    patch.object(operation_store, "list_tasks", return_value={"ok": True, "items": [{"id": 99, "status": bad_task_status}], "total": 1}),
                    patch.object(operation_store, "get_task", return_value=detail),
                ):
                    res = legacy_strict_precheck(check_tasks=True)
                    scan = res["task_scan"]
                    assert scan["status"] == "checked"
                    assert scan["frozen_tasks"] == []
                    assert [item["task_id"] for item in scan["unknown_status_tasks"]] == [99]
                    assert res["ready_for_rollback"] is False

    def test_scan_uses_detail_status_without_falling_back_to_list_status(self):
        snapshot = {"config_snapshot": {"auth_profile_mode": "device_profile"}}
        listed = {"ok": True, "items": [{"id": 99, "status": "success"}], "total": 1}

        def _make_detail(task_status_mode: object, run_status: str = "success") -> dict:
            detail = {
                "id": 99,
                "task_type": "live_check",
                "data": snapshot,
                "runs": [{"id": 901, "status": run_status, "data": {}}],
            }
            if task_status_mode != "__MISSING__":
                detail["status"] = task_status_mode
            return detail

        with (
            patch.object(configuration_identity, "configured", return_value=True),
            patch.object(runtime, "load_values", return_value=None),
            patch.dict(os.environ, {"PYTHON_DOTENV_DISABLED": "1", "ACCOUNT_AUTH_PROFILE_MODE": "current"}),
            patch.object(operation_store, "list_tasks", return_value=listed),
        ):
            for case in ("__MISSING__", None, "", "   "):
                with self.subTest(detail_status=case), patch.object(
                    operation_store, "get_task", return_value=_make_detail(case),
                ):
                    res = legacy_strict_precheck(check_tasks=True)
                    scan = res["task_scan"]
                    assert scan["status"] == "checked"
                    assert scan["frozen_tasks"] == []
                    assert scan["active_tasks"] == []
                    assert [item["task_id"] for item in scan["unknown_status_tasks"]] == [99]
                    assert res["ready_for_rollback"] is False

            for case_name, task_status, run_status, bucket, expected_ready in (
                ("valid_terminal", "success", "success", "frozen_tasks", True),
                ("active_task", "running", "success", "active_tasks", False),
                ("active_run", "success", "running", "active_tasks", False),
                ("unknown_run", "success", "unknown_run", "unknown_status_tasks", False),
            ):
                with self.subTest(case=case_name), patch.object(
                    operation_store, "get_task", return_value=_make_detail(task_status, run_status),
                ):
                    res = legacy_strict_precheck(check_tasks=True)
                    scan = res["task_scan"]
                    assert scan["status"] == "checked"
                    for name in ("frozen_tasks", "active_tasks", "unknown_status_tasks"):
                        expected_ids = [99] if name == bucket else []
                        assert [item["task_id"] for item in scan[name]] == expected_ids
                    assert res["ready_for_rollback"] is expected_ready
