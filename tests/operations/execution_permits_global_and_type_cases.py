"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
import os
import time
from unittest.mock import patch
from cryptography.fernet import Fernet
from core.operations import concurrency, permit_lifecycle, settlement, task_gateway
from core.storage import postgres, runtime_config
from core.storage.operations import permits
from tests.storage_support import execution_permits_scenario
from tests.storage_support import execution_permits_facts as facts
from tests.storage_support import bulk_lifecycle_facts as lifecycle


class ExecutionPermitTestsPart1:
    def setUp(self):
        super().setUp()
        self.key = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()})
        self.key.start()
        self.addCleanup(self.key.stop)
        from core.storage.operations import legacy_task_store

        for name, value in (("_SCHEMA", self.schema), ("_READY_KEY", "")):
            legacy = patch.object(legacy_task_store, name, value)
            legacy.start()
            self.addCleanup(legacy.stop)
        legacy_task_store.init()
        self.contexts = []
        self.addCleanup(self._stop_settlement)
        self.addCleanup(self._release_all)
        lifecycle.initialize_execution_permits()
        # PostgresTestCase truncates every table between methods, including
        # the durable settlement capability marker. Re-run startup migration
        # after resetting this same-schema readiness cache.
        lifecycle.reset_operation_readiness()
        lifecycle.initialize_operation_store()
        self.assertTrue(settlement.start_runtime(domain=permits._settlement_domain()))

    def _release_all(self):
        for context in self.contexts:
            if context.released:
                continue
            responsibility = settlement.responsibility(context)
            if (responsibility is not None and responsibility.intent is None
                    and not responsibility.callback_active
                    and not responsibility._callback_started):
                # Tests that only inspect an admitted native Run must hand the
                # actual unstarted generation back before the schema is reset.
                task_gateway.rollback_admission(context, reason="test_unstarted_cleanup")
                continue
            concurrency.release_execution(context)

    def _stop_settlement(self):
        deadline = time.monotonic() + 10
        drained = settlement.drain_runtime(deadline)
        stopped = settlement.stop_runtime(deadline)
        legacy_stopped = concurrency.stop_release_runtime(deadline)
        self.assertTrue(drained, settlement.runtime_status())
        self.assertTrue(stopped, settlement.runtime_status())
        self.assertTrue(legacy_stopped, concurrency.release_runtime_status())

    def _await_permit_cleanup(self):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            release_status = concurrency.release_runtime_status()
            if (not concurrency.active_execution_keys()
                    and settlement.active_counts()["registered"] == 0
                    and not any(release_status.values())):
                return
            time.sleep(.01)
        self.fail({"active_permits": len(concurrency.active_execution_keys()),
                   "settlement": settlement.runtime_status(),
                   "release": concurrency.release_runtime_status()})

    def policy(self, **updates):
        from config.concurrency import policy_values

        values = policy_values({})
        values.update(updates)
        runtime_config.write_values({key: str(value) for key, value in values.items()}, activate=True, source="test")

    def admit(self, key, task_type="live_check", **kwargs):
        result = concurrency.try_admit_and_claim(
            execution_key=key, task_type=task_type,
            claim=kwargs.pop("claim", lambda conn, execution_id: {"id": 1}), **kwargs,
        )
        if result.context:
            self.contexts.append(result.context)
        return result

    def test_global_and_type_limits_allow_unused_type_capacity(self):
        self.policy(GLOBAL_TASK_WORKERS=10, ACCOUNT_LIVE_CHECK_WORKERS=4,
                    ACCOUNT_PLAN_CHECK_WORKERS=6, CODEX_OAUTH_WORKERS=2)
        for index in range(4):
            self.assertTrue(self.admit(f"live:{index}"))
        self.assertIn("type_capacity", self.admit("live:overflow").blocked_by)
        for index in range(6):
            self.assertTrue(self.admit(f"plan:{index}", "plan_check"))
        self.assertIn("global_capacity", self.admit("codex:overflow", "codex_retry").blocked_by)
        self.assertEqual(10, concurrency.get_concurrency_status()["global"]["occupied"])

    def test_batch_and_account_scopes_are_atomic(self):
        self.policy(GLOBAL_TASK_WORKERS=4)
        first = self.admit("one", "plan_check", batch_key="b1", batch_limit=1,
                           extra_scopes=[{"kind": "account", "key": "a1", "limit": 1}])
        self.assertTrue(first)
        blocked = self.admit("two", "plan_check", batch_key="b1", batch_limit=1)
        self.assertIn("batch_capacity", blocked.blocked_by)
        self.assertEqual(1, concurrency.get_concurrency_status()["global"]["occupied"])
        self.assertIn("account_busy", self.admit("three", extra_scopes=[{"kind": "account", "key": "a1", "limit": 1}]).blocked_by)
        self.assertTrue(self.admit("other-batch", "plan_check", batch_key="b2", batch_limit=1))

    def test_same_execution_key_cannot_reenter_until_worker_exit(self):
        self.policy(GLOBAL_TASK_WORKERS=3)
        first = self.admit("stable")
        self.assertTrue(first)
        # Run 终态或 defer 的业务写回不会释放执行许可。
        self.assertIn("execution_active", self.admit("stable").blocked_by)
        self.assertTrue(concurrency.release_execution(first.context))
        self.assertFalse(concurrency.release_execution(first.context))
        second = self.admit("stable")
        self.assertTrue(second)
        self.assertFalse(concurrency.release_permit(first.context.permit_id, first.context.execution_id))
        self.assertTrue(concurrency.validate_execution(second.context))

    def test_claim_failure_rolls_back_its_business_write(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        with facts.scope_1():
            facts.claim_failure_rolls_back_its_business_write_facts_1()

        def rejected(conn, execution_id):
            with conn.cursor() as cur:
                cur.execute(f"INSERT INTO {postgres.qualified('permit_claim_probe')} VALUES (1)")
            return None

        self.assertFalse(self.admit("rejected", claim=rejected))
        with facts.scope_1():
            observed_3 = facts.claim_failure_rolls_back_its_business_write_facts_3()
            self.assertEqual(0, observed_3[0])
        self.assertEqual(0, concurrency.get_concurrency_status()["global"]["occupied"])

    def test_config_lowering_drains_and_increasing_refills(self):
        self.policy(GLOBAL_TASK_WORKERS=3)
        for index in range(3):
            self.assertTrue(self.admit(f"old:{index}"))
        self.policy(GLOBAL_TASK_WORKERS=1)
        self.assertTrue(concurrency.get_concurrency_status()["global"]["draining"])
        self.assertIn("global_capacity", self.admit("new", "plan_check").blocked_by)
        self.policy(GLOBAL_TASK_WORKERS=4)
        self.assertTrue(self.admit("new", "plan_check"))

    def test_old_install_requires_explicit_complete_migration(self):
        runtime_config.write_values({"ACCOUNT_BATCH_WORKERS": "7"}, activate=True, source="test")
        result = self.admit("old-install")
        self.assertIn("concurrency_policy_migration_required", result.blocked_by)
        self.assertTrue(concurrency.get_concurrency_status()["migration_required"])
        self.policy(GLOBAL_TASK_WORKERS=3)
        self.assertTrue(self.admit("old-install"))

    def test_global_one_nested_sync_steps_reuse_the_same_permit(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        admitted = self.admit("nested-plan", "plan_check")
        with concurrency.execution_scope(admitted.context):
            with concurrency.execution_scope(admitted.context):
                self.assertIs(admitted.context, concurrency.current_execution())
                self.assertEqual(1, concurrency.get_concurrency_status()["global"]["occupied"])
        self.assertEqual(1, concurrency.get_concurrency_status()["global"]["occupied"])

    def test_persistent_type_and_batch_fairness(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        current = self.admit("current", "token_refresh", batch_key="b0", batch_limit=3)
        self.assertFalse(self.admit("next-token", "token_refresh", batch_key="b0", batch_limit=3))
        self.assertFalse(self.admit("next-live", "live_check"))
        concurrency.release_execution(current.context)
        self.assertIn("fairness_turn", self.admit("next-token", "token_refresh", batch_key="b0", batch_limit=3).blocked_by)
        following = self.admit("next-live", "live_check")
        self.assertTrue(following)
        concurrency.release_execution(following.context)
        token = self.admit("next-token", "token_refresh", batch_key="b0", batch_limit=3)
        self.assertTrue(token)
        self.assertFalse(self.admit("batch-zero", "token_refresh", batch_key="b0", batch_limit=3))
        self.assertFalse(self.admit("batch-one", "token_refresh", batch_key="b1", batch_limit=3))
        concurrency.release_execution(token.context)
        self.assertIn("fairness_turn", self.admit("batch-zero", "token_refresh", batch_key="b0", batch_limit=3).blocked_by)
        self.assertTrue(self.admit("batch-one", "token_refresh", batch_key="b1", batch_limit=3))

    def test_paused_batch_does_not_block_other_type_or_batch(self):
        self.policy(GLOBAL_TASK_WORKERS=4)

        def paused(conn, execution_id):
            raise permits.ClaimUnavailable("batch_paused")

        waiting = self.admit("paused", "live_check", batch_key="a", batch_limit=2, claim=paused)
        self.assertEqual(("batch_paused",), waiting.blocked_by)
        self.assertEqual(0, concurrency.get_concurrency_status()["global"]["occupied"])
        other_type = self.admit("other-type", "plan_check")
        self.assertTrue(other_type)
        concurrency.release_execution(other_type.context)
        other_batch = self.admit("other-batch", "live_check", batch_key="b", batch_limit=2)
        self.assertTrue(other_batch)
        concurrency.release_execution(other_batch.context)
        self.assertTrue(self.admit("paused", "live_check", batch_key="a", batch_limit=2))

    def test_recovery_keeps_live_owner_despite_stale_heartbeat(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        admitted = self.admit("live-owner")
        execution_permits_scenario.recovery_keeps_live_owner_despite_stale_heartbeat_database_3()
        self.assertEqual(0, concurrency.recover_execution_permits()["released"])
        self.assertTrue(concurrency.validate_execution(admitted.context))

    def test_pid_reuse_is_verified_using_process_start(self):
        owner = permits.current_owner()
        owner["process_start"] = "已退出的旧进程启动身份"
        self.assertEqual("exited", concurrency.owner_liveness(owner))
        owner["host_id"] = "other-host"
        self.assertEqual("unverified", concurrency.owner_liveness(owner))

    def test_release_failure_after_thread_exit_is_retried(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        admitted = self.admit("release-retry")
        original = permit_lifecycle.release_permit
        with patch.object(permit_lifecycle, "release_permit", side_effect=OSError("测试数据库暂断")):
            self.assertFalse(concurrency.release_execution(admitted.context))
            self.assertFalse(admitted.context.released)
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline and not admitted.context.released:
            time.sleep(.05)
        self.assertTrue(admitted.context.released)
        self.assertFalse(original(admitted.context.permit_id, admitted.context.execution_id))
