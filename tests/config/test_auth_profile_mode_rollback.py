"""P2 #4 专项回归：ACCOUNT_AUTH_PROFILE_MODE 实际来源恢复、无覆盖恢复、冻结任务隔离与重升冲突闭环。"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import config as config_package
from config import account as account_cfg, env_loader, runtime, schema, schema_validation
from core.accounts.liveness import service as liveness_service
from core.operations import task_center_retry
from core.storage.operations import runtime as runtime_ops, store as operation_store
from tests.operations.support_operation_store import OperationStoreFixture
from tests.storage_support.runtime_config_editor import offline_editor
from tools.maintenance.auth_profile_mode_rollback import (
    inspect_auth_profile_mode,
    legacy_strict_precheck,
    main as rollback_cli_main,
    restore_auth_profile_mode,
    reupgrade_auth_profile_mode,
)
from webui import config_editor


def test_restore_db_and_env_sources_with_legacy_precheck_and_reupgrade_conflicts():
    # 1) DB 模式原有显式覆盖 account_stable -> 升级改保存 device_profile -> 旧版预检失败 -> 恢复原覆盖 -> 重升冲突检查
    with offline_editor('WEBUI_AUTH_CODE="code"\n', {
        "ACCOUNT_AUTH_PROFILE_MODE": "account_stable",
        "ACCOUNT_PLAN_CHECK_WORKERS": "6",
        "CONCURRENCY_POLICY_REVISION": "1",
    }) as (_, repository):
        runtime.load_values(force=True)
        config_package.reload_all()
        pre_upgrade = inspect_auth_profile_mode(check_tasks=False)
        assert pre_upgrade["configured_value"] == "account_stable"
        assert pre_upgrade["configured_source"] == "database"
        assert pre_upgrade["legacy_precheck"]["strict_ok"] is True

        config_editor.update_config({"ACCOUNT_AUTH_PROFILE_MODE": "device_profile"})
        assert inspect_auth_profile_mode(check_tasks=False)["legacy_precheck"]["strict_ok"] is False

        wrong_rev = restore_auth_profile_mode(target="account_stable", expected_revision=999999, apply=True)
        assert wrong_rev["ok"] is False and wrong_rev["reason"] == "revision_conflict"
        assert repository.values["ACCOUNT_AUTH_PROFILE_MODE"] == "device_profile"

        rev_before_restore = repository.revision
        restored = restore_auth_profile_mode(
            target="account_stable", expected_revision=rev_before_restore, apply=True,
        )
        assert restored["ok"] is True and restored["applied"] is True
        assert restored["after"]["configured_value"] == "account_stable"
        assert restored["after"]["configured_source"] == "database"
        assert restored["legacy_precheck"]["strict_ok"] is True
        rollback_rev = restored["persisted_db_revision"]

        # 回退期间无关配置变更 + 人工修改该键时的冲突核对
        config_editor.update_config({"ACCOUNT_PLAN_CHECK_WORKERS": 9})
        drift_blocked = reupgrade_auth_profile_mode(
            target="device_profile",
            expected_revision=rollback_rev,
            expected_value="account_stable",
            expected_source="database",
            apply=True,
        )
        assert drift_blocked["ok"] is False and drift_blocked["reason"] == "revision_conflict"

        reupgraded = reupgrade_auth_profile_mode(
            target="device_profile",
            expected_revision=rollback_rev,
            expected_value="account_stable",
            expected_source="database",
            allow_unrelated_revision_drift=True,
            apply=True,
        )
        assert reupgraded["ok"] is True and reupgraded["applied"] is True
        assert reupgraded["after"]["configured_value"] == "device_profile"
        assert repository.values["ACCOUNT_PLAN_CHECK_WORKERS"] == "9"

        # 回退期间若人工改为其他模式，config_conflict 拒绝覆写
        config_editor.update_config({"ACCOUNT_AUTH_PROFILE_MODE": "current"})
        conflict = reupgrade_auth_profile_mode(
            target="device_profile",
            expected_value="account_stable",
            expected_source="database",
            allow_unrelated_revision_drift=True,
            apply=True,
        )
        assert conflict["ok"] is False and conflict["reason"] == "config_conflict"
        assert repository.values["ACCOUNT_AUTH_PROFILE_MODE"] == "current"

    # 2) 受控非数据库 .env 模式（无 DB）下的来源恢复
    saved_state = config_package.capture_reload_state()
    try:
        with TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text('ACCOUNT_AUTH_PROFILE_MODE="device_profile"\n', encoding="utf-8")
            with (
                patch.object(env_loader, "_ENV_PATH", env_path),
                patch.dict(os.environ, {"PYTHON_DOTENV_DISABLED": "1", "DATABASE_URL": "", "ACCOUNT_AUTH_PROFILE_MODE": "device_profile"}),
                patch.object(schema, "_PUBLISHED_SNAPSHOT", None),
                patch.object(runtime, "_automatic_database_allowed", return_value=False),
            ):
                runtime.reset_cache()
                config_package.reload_all()
                assert legacy_strict_precheck(check_tasks=False)["strict_ok"] is False
                env_res = restore_auth_profile_mode(target="current", apply=True)
                assert env_res["ok"] is True and env_res["applied"] is True
                assert env_res["after"]["configured_value"] == "current"
                assert env_res["after"]["configured_source"] == "env"
                assert legacy_strict_precheck(check_tasks=False)["strict_ok"] is True
                assert 'ACCOUNT_AUTH_PROFILE_MODE="current"' in env_path.read_text(encoding="utf-8")
    finally:
        config_package.restore_reload_state(saved_state)


def test_restore_original_unoverridden_default_and_atomic_rollback_on_reload_error():
    # DB 原无 ACCOUNT_AUTH_PROFILE_MODE 覆盖 -> 曾显式保存 device_profile -> 恢复无覆盖 default -> 旧版严格加载与后续重升
    with offline_editor('WEBUI_AUTH_CODE="code"\n', {
        "ACCOUNT_PLAN_CHECK_WORKERS": "6",
        "CONCURRENCY_POLICY_REVISION": "1",
    }) as (env_path, repository):
        runtime.load_values(force=True)
        config_package.reload_all()
        baseline = inspect_auth_profile_mode(check_tasks=False)
        assert baseline["configured_source"] == "default"
        assert baseline["configured"] is False
        assert baseline["configured_value"] == "device_profile"

        config_editor.update_config({"ACCOUNT_AUTH_PROFILE_MODE": "device_profile"})
        assert inspect_auth_profile_mode(check_tasks=False)["legacy_precheck"]["strict_ok"] is False

        # 注入 reload_all 失败：必须完整回滚 repository/env/snapshot
        before_bytes = env_path.read_bytes()
        before_repo = deepcopy(repository.values)
        before_rev = repository.revision
        with patch.object(config_package, "reload_all", side_effect=RuntimeError("reload_boom")):
            try:
                restore_auth_profile_mode(target="default", expected_revision=before_rev, apply=True)
                raise AssertionError("预期 reload 失败应抛出")
            except RuntimeError:
                pass
        assert repository.values == before_repo
        assert repository.revision == before_rev
        assert env_path.read_bytes() == before_bytes
        assert schema.resolve_config()["ACCOUNT_AUTH_PROFILE_MODE"].value == "device_profile"
        assert schema.resolve_config()["ACCOUNT_AUTH_PROFILE_MODE"].source == "database"

        # 正常恢复无覆盖 default
        restored = restore_auth_profile_mode(target="default", expected_revision=before_rev, apply=True)
        assert restored["ok"] is True
        assert restored["after"]["configured_source"] == "default"
        assert restored["after"]["configured"] is False
        assert restored["after"]["published_value"] == "device_profile"
        assert restored["after"]["published_source"] == "default"
        assert account_cfg.ACCOUNT_AUTH_PROFILE_MODE == "device_profile"
        assert restored["legacy_precheck"]["strict_ok"] is True
        assert restored["legacy_precheck"]["legacy_mode_value"] == "current"
        assert restored["legacy_precheck"]["legacy_mode_source"] == "default"
        assert restored["legacy_precheck"]["legacy_mode_configured"] is False

        # 无覆盖状态下修改无关项仍可通过严格校验，且 reupgrade(target="default") 不注入显式覆盖
        config_editor.update_config({"ACCOUNT_PLAN_CHECK_WORKERS": 8})
        reup = reupgrade_auth_profile_mode(
            target="default", expected_value="device_profile", expected_source="default",
            allow_unrelated_revision_drift=True, apply=True,
        )
        assert reup["ok"] is True
        assert reup["after"]["configured_source"] == "default"
        assert reup["after"]["configured_value"] == "device_profile"
        assert repository.values["ACCOUNT_PLAN_CHECK_WORKERS"] == "8"


class AuthProfileRollbackTaskIsolationTests(OperationStoreFixture):
    def test_active_blocks_precheck_frozen_isolated_and_cli_exit_codes(self):
        # 在真实隔离 PostgreSQL 操作任务表中写入活跃 & 终态 device_profile / 兼容任务
        t_new = runtime_ops.create_runtime_task(
            task_type="live_check", account_id=101, email="active-dp@example.test",
            data={"config_snapshot": {"auth_profile_mode": "device_profile"}},
        )
        t_plan = runtime_ops.create_runtime_task(
            task_type="plan_check", account_id=102, email="frozen-plan@example.test",
            data={"config_snapshot": {"auth_profile_mode": "device_profile", "auto_refresh_at_enabled": True}},
        )
        runtime_ops.finish_run(t_plan["run"]["id"], status="success", message="done")
        t_legacy = runtime_ops.create_runtime_task(
            task_type="live_check", account_id=103, email="legacy-empty@example.test",
            data={"config_snapshot": {}},
        )
        runtime_ops.finish_run(t_legacy["run"]["id"], status="failed", error="err")

        with patch.object(runtime, "load_values", return_value=None), patch.dict(
            os.environ, {"PYTHON_DOTENV_DISABLED": "1", "ACCOUNT_AUTH_PROFILE_MODE": "current"},
        ):
            blocked = legacy_strict_precheck(check_tasks=True)
            assert blocked["strict_ok"] is True
            assert blocked["ready_for_rollback"] is False
            assert [item["task_id"] for item in blocked["task_scan"]["active_tasks"]] == [t_new["id"]]
            assert [item["task_id"] for item in blocked["task_scan"]["frozen_tasks"]] == [t_plan["id"]]

            # CLI precheck 在存在活跃 device_profile 任务时退出码为 1，且输出脱敏不含邮箱
            buf = StringIO()
            with patch("sys.stdout", buf):
                code = rollback_cli_main(["precheck", "--check-tasks"])
            assert code == 1
            assert "active-dp@example.test" not in buf.getvalue()
            assert "frozen-plan@example.test" not in buf.getvalue()

            # 排空活跃任务后，precheck 通过；冻结快照原封不动保留在数据库
            runtime_ops.finish_run(t_new["run"]["id"], status="cancelled", message="drained")
            buf2 = StringIO()
            with patch("sys.stdout", buf2):
                code2 = rollback_cli_main(["precheck", "--check-tasks"])
            assert code2 == 0
            parsed = json.loads(buf2.getvalue())
            assert parsed["ready_for_rollback"] is True
            assert parsed["task_scan"]["active_tasks"] == []
            assert {item["task_id"] for item in parsed["task_scan"]["frozen_tasks"]} == {t_new["id"], t_plan["id"]}

        # 验证配置恢复不触碰历史任务冻结快照；旧版两选项行为拒绝 device_profile、放行兼容快照
        detail_plan = operation_store.get_task(t_plan["id"], include_events=False)
        assert detail_plan["runs"][-1]["data"]["config_snapshot"]["auth_profile_mode"] == "device_profile"
        detail_legacy = operation_store.get_task(t_legacy["id"], include_events=False)
        legacy_snap = detail_legacy["data"]["config_snapshot"]
        current_field = schema.CONFIG_SCHEMA["ACCOUNT_AUTH_PROFILE_MODE"]
        legacy_field = replace(
            current_field,
            options=tuple(o for o in current_field.options if o.value in {"current", "account_stable"}),
            default="current",
        )
        assert schema_validation._validate_value(legacy_field, "current", strict=True) == "current"
        try:
            liveness_service._resolve_protocol_identity(102, "protocol_v3", {"auth_profile_mode": "invalid_enum"})
            raise AssertionError("应拒绝未知枚举")
        except ValueError:
            pass
        with patch("core.accounts.device_profile_service.resolve_account_device_identity") as res:
            assert liveness_service._resolve_protocol_identity(103, "protocol_v3", legacy_snap) is None
            res.assert_not_called()
        updates, failure = task_center_retry._prepare(
            {"runs": [{"data": {"config_snapshot": {}}}]}, "plan", {}, {},
            {"plan_current": {"auth_profile_mode": "device_profile", "auto_refresh_at_enabled": True}},
        )
        assert failure is None and updates["config_snapshot"]["auth_profile_mode"] == "current"
