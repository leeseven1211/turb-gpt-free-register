"""真实隔离 PostgreSQL 多连接配置回退与重升并发回归（不使用内存替身）。"""
from __future__ import annotations

from unittest.mock import patch

import config as config_package
from tests.storage_support.auth_profile_rollback_pg import (
    fail_next_values_insert,
    isolated_active_runtime_config,
    read_persisted_state,
    run_contended_pg_commit,
)
from tests.support_pg import PostgresTestCase
from tools.maintenance.auth_profile_mode_rollback import (
    legacy_strict_precheck,
    restore_auth_profile_mode,
    reupgrade_auth_profile_mode,
)


class AuthProfileRollbackPostgresConcurrencyTests(PostgresTestCase):
    def test_stale_expected_revision_rejected_after_pg_advisory_lock_wait(self):
        with isolated_active_runtime_config({
            "ACCOUNT_AUTH_PROFILE_MODE": "device_profile",
            "ACCOUNT_PLAN_CHECK_WORKERS": "6",
            "CONCURRENCY_POLICY_REVISION": "1",
        }):
            out = run_contended_pg_commit(
                {"ACCOUNT_AUTH_PROFILE_MODE": "account_stable"},
                lambda: restore_auth_profile_mode(target="current", expected_revision=1, apply=True),
            )
            assert out["waiter_observed"] is True
            assert out["second_was_blocked"] is True
            assert out["second_error"] is None
            res = out["second_result"]
            assert res["ok"] is False and res["reason"] == "revision_conflict"
            assert res["expected_revision"] == 1 and res["actual_revision"] == 2
            db_after = out["db_after"]
            assert db_after["revision"] == 2
            assert db_after["history_revisions"] == [1, 1, 1, 2]
            assert db_after["values"]["ACCOUNT_AUTH_PROFILE_MODE"] == "account_stable"

    def test_value_and_source_conflicts_rejected_after_lock_wait_across_shared_paths(self):
        # 1) 同键值变更冲突（允许无关版本漂移时仍必须在 PG 事务锁内重读并拒写）
        with isolated_active_runtime_config({
            "ACCOUNT_AUTH_PROFILE_MODE": "current",
            "ACCOUNT_PLAN_CHECK_WORKERS": "6",
            "CONCURRENCY_POLICY_REVISION": "1",
        }):
            out = run_contended_pg_commit(
                {"ACCOUNT_AUTH_PROFILE_MODE": "account_stable"},
                lambda: reupgrade_auth_profile_mode(
                    target="device_profile",
                    expected_revision=1,
                    expected_value="current",
                    expected_source="database",
                    allow_unrelated_revision_drift=True,
                    apply=True,
                ),
            )
            assert out["waiter_observed"] is True and out["second_was_blocked"] is True
            assert out["second_error"] is None
            res = out["second_result"]
            assert res["ok"] is False and res["reason"] == "config_conflict"
            assert res["conflict_field"] == "value"
            assert res["actual"] == "account_stable"
            assert out["db_after"]["revision"] == 2
            assert out["db_after"]["values"]["ACCOUNT_AUTH_PROFILE_MODE"] == "account_stable"

        # 2) default 共用路径：原无覆盖（source=default），并发写入 database 覆盖后拒写
        self._truncate_and_test_default_source_conflict()

    def _truncate_and_test_default_source_conflict(self):
        from tests.storage_support.isolation import truncate_schema

        truncate_schema(self.schema)
        with isolated_active_runtime_config({
            "ACCOUNT_PLAN_CHECK_WORKERS": "6",
            "CONCURRENCY_POLICY_REVISION": "1",
        }):
            out = run_contended_pg_commit(
                {"ACCOUNT_AUTH_PROFILE_MODE": "current"},
                lambda: reupgrade_auth_profile_mode(
                    target="default",
                    expected_source="default",
                    allow_unrelated_revision_drift=True,
                    apply=True,
                ),
            )
            assert out["waiter_observed"] is True and out["second_was_blocked"] is True
            assert out["second_error"] is None
            res = out["second_result"]
            assert res["ok"] is False and res["reason"] == "config_conflict"
            assert res["conflict_field"] == "source"
            assert res["actual"] == "database"
            assert out["db_after"]["revision"] == 2
            assert out["db_after"]["values"]["ACCOUNT_AUTH_PROFILE_MODE"] == "current"

    def test_unrelated_drift_preserved_and_shared_atomic_paths_commit_to_pg(self):
        with isolated_active_runtime_config({
            "ACCOUNT_AUTH_PROFILE_MODE": "current",
            "ACCOUNT_PLAN_CHECK_WORKERS": "6",
            "CONCURRENCY_POLICY_REVISION": "1",
        }):
            out = run_contended_pg_commit(
                {"ACCOUNT_PLAN_CHECK_WORKERS": "11"},
                lambda: reupgrade_auth_profile_mode(
                    target="device_profile",
                    expected_revision=1,
                    expected_value="current",
                    expected_source="database",
                    allow_unrelated_revision_drift=True,
                    apply=True,
                ),
            )
            assert out["waiter_observed"] is True and out["second_was_blocked"] is True
            assert out["second_error"] is None
            res = out["second_result"]
            assert res["ok"] is True and res["persisted_db_revision"] == 3
            assert out["db_after"]["revision"] == 3
            assert out["db_after"]["values"]["ACCOUNT_AUTH_PROFILE_MODE"] == "device_profile"
            assert out["db_after"]["values"]["ACCOUNT_PLAN_CHECK_WORKERS"] == "11"

            # 继续同一隔离真实库，验证 default 与 account_stable 共用原子路径及无关配置保留
            r_def = restore_auth_profile_mode(target="default", expected_revision=3, apply=True)
            assert r_def["ok"] is True and r_def["persisted_db_revision"] == 4
            assert r_def["after"]["configured_source"] == "default"
            assert r_def["legacy_precheck"]["strict_ok"] is True
            assert r_def["legacy_precheck"]["legacy_mode_value"] == "current"
            assert r_def["legacy_precheck"]["legacy_mode_source"] == "default"
            db_rev4 = read_persisted_state()
            assert db_rev4["revision"] == 4
            assert db_rev4["values"]["ACCOUNT_AUTH_PROFILE_MODE"] == ""
            assert db_rev4["values"]["ACCOUNT_PLAN_CHECK_WORKERS"] == "11"

            r_acc = restore_auth_profile_mode(target="account_stable", expected_revision=4, apply=True)
            assert r_acc["ok"] is True and r_acc["persisted_db_revision"] == 5
            assert legacy_strict_precheck(check_tasks=False)["strict_ok"] is True
            db_rev5 = read_persisted_state()
            assert db_rev5["revision"] == 5
            assert db_rev5["values"]["ACCOUNT_AUTH_PROFILE_MODE"] == "account_stable"
            assert db_rev5["values"]["ACCOUNT_PLAN_CHECK_WORKERS"] == "11"

    def test_reload_failure_and_pg_write_failure_roll_back_while_keeping_prior_commits(self):
        with isolated_active_runtime_config({
            "ACCOUNT_AUTH_PROFILE_MODE": "device_profile",
            "ACCOUNT_PLAN_CHECK_WORKERS": "6",
            "CONCURRENCY_POLICY_REVISION": "1",
        }) as env_path:
            env_bytes_before = env_path.read_bytes()
            snap_before = config_package.non_sensitive_snapshot()

            def reload_failing_action():
                with patch.object(config_package, "reload_all", side_effect=RuntimeError("pg_reload_boom")):
                    return reupgrade_auth_profile_mode(
                        target="default",
                        expected_value="device_profile",
                        allow_unrelated_revision_drift=True,
                        apply=True,
                    )

            out = run_contended_pg_commit({"ACCOUNT_PLAN_CHECK_WORKERS": "13"}, reload_failing_action)
            assert out["waiter_observed"] is True and out["second_was_blocked"] is True
            assert out["second_error"] == {"type": "RuntimeError", "message": "pg_reload_boom"}
            db_after = out["db_after"]
            assert db_after["revision"] == 2
            assert db_after["history_revisions"] == [1, 1, 1, 2]
            assert db_after["values"]["ACCOUNT_AUTH_PROFILE_MODE"] == "device_profile"
            assert db_after["values"]["ACCOUNT_PLAN_CHECK_WORKERS"] == "13"
            assert env_path.read_bytes() == env_bytes_before
            assert config_package.non_sensitive_snapshot() is snap_before

            # 在同一真实库（当前 rev 2, WORKERS="13"）先放行并发提交 WORKERS="15"（rev 3），
            # 再在预期 rev=3 写入阶段注入 runtime_config_values 插入失败，验证整笔 PG 回滚
            def write_failing_action():
                with fail_next_values_insert():
                    return restore_auth_profile_mode(target="current", expected_revision=3, apply=True)

            out2 = run_contended_pg_commit({"ACCOUNT_PLAN_CHECK_WORKERS": "15"}, write_failing_action)
            assert out2["waiter_observed"] is True and out2["second_was_blocked"] is True
            assert out2["second_error"] == {"type": "RuntimeError", "message": "injected_pg_values_insert_failure"}
            db_after2 = out2["db_after"]
            assert db_after2["revision"] == 3
            assert db_after2["history_revisions"] == [1, 1, 1, 2, 3]
            assert db_after2["values"]["ACCOUNT_AUTH_PROFILE_MODE"] == "device_profile"
            assert db_after2["values"]["ACCOUNT_PLAN_CHECK_WORKERS"] == "15"
            assert env_path.read_bytes() == env_bytes_before
