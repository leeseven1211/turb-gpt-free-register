"""真实执行承载满额时仍展示数据库容量原因，观察不能认领或改变调度。"""
from __future__ import annotations
from core.storage.operations.bulk_selection_freeze import freeze_account_selection


from types import SimpleNamespace
from unittest.mock import Mock, patch


from core.operations import concurrency, concurrency_policy, operation_run_dispatcher, task_gateway
from core.storage.operations import permits, store
from tests.operations.support_concurrency_wait import ConcurrencyWaitFixture
from tests.storage_support import operations_wait_facts as fixture
from tests.storage_support import record_fixtures


class ConcurrencyWaitObservationTests(ConcurrencyWaitFixture):


    def test_zero_slots_for_the_whole_carrier_records_global_wait_without_claim_or_wakeup(self):
        self.policy(GLOBAL_TASK_WORKERS=1, ACCOUNT_LIVE_CHECK_WORKERS=1, ACCOUNT_PLAN_CHECK_WORKERS=1)
        self.admit(self.queued("live_check"))
        waiting = self.queued("plan_check")
        before = {key: waiting.get(key) for key in ("status", "execution_id", "run_no", "next_attempt_at", "data")}
        self.dispatch_full(("live_check", "plan_check"))
        request = self.request(waiting["id"])
        self.assertEqual(["global_capacity"], request["blocked_by"])
        self.assertTrue(request["observed_only"])
        after = store.get_run(waiting["id"])
        self.assertEqual(before, {key: after.get(key) for key in before})
        self.assertEqual([{"code": "global_capacity", "occupied": 1, "limit": 1,
                           "scope_kind": "global", "scope_key": "deployment"}], after["admission_wait_reasons"])
        self.assertEqual("global_capacity", store.get_task(waiting["task_id"], include_events=False)["admission_wait_reason"])
        status = concurrency.get_concurrency_status()
        self.assertEqual(1, status["global"]["occupied"])
        plan = next(row for row in status["types"] if row["key"] == "plan_check")
        self.assertIn("global_capacity", plan["blocked_by"])

    def test_full_carrier_capacity_is_read_once_for_all_candidates(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        for _ in range(8):
            self.queued("plan_check")
        full = SimpleNamespace(available_slots=Mock(return_value=0), try_submit=Mock())
        handlers = {"plan_check": (Mock(), ("native_operations",))}
        with patch.object(task_gateway, "_executor", return_value=full), patch.dict(
            task_gateway._DISPATCH_HANDLERS, handlers, clear=True
        ), patch.dict(task_gateway._DISPATCH_CAPACITY_HANDLERS, {}, clear=True):
            self.assertEqual(0, task_gateway.dispatch_registered_once(limit=8))
        full.available_slots.assert_called_once_with()
        full.try_submit.assert_not_called()

    def test_many_waiters_share_fixed_sql_budget_and_unchanged_observation_does_not_write(self):

        self.policy(GLOBAL_TASK_WORKERS=1)
        self.admit(self.queued("live_check"))
        waiting = [self.queued("plan_check") for _ in range(64)]
        with fixture.measure_wait_observation() as queries, patch.object(concurrency_policy, "_policy", wraps=concurrency_policy._policy) as policy:
            first = task_gateway.observe_operation_runs(waiting)
        self.assertEqual(1, policy.call_count)
        self.assertEqual({("global_capacity",)}, {item.blocked_by for item in first})
        first_count = len(queries)
        self.assertLessEqual(first_count, 12, queries)
        self.assertEqual(1, sum(row["request_insert"] for row in queries))
        before = self.request(waiting[-1]["id"])
        queries.clear()
        with fixture.measure_wait_observation() as queries:
            second = task_gateway.observe_operation_runs(waiting)
        self.assertLessEqual(len(queries), first_count)
        self.assertEqual(first, second)
        self.assertFalse(any(row["write"] for row in queries), queries)
        self.assertEqual(before, self.request(waiting[-1]["id"]))
        queries.clear()
        with fixture.measure_wait_observation() as queries:
            task_gateway.observe_operation_runs(waiting[:8])
        self.assertEqual(first_count - 1, len(queries))

    def test_many_observation_reads_managed_batch_limit_once(self):
        from core.bulk_operations import adapters, catalog
        from core.storage.operations import bulk

        self.policy(GLOBAL_TASK_WORKERS=3)
        bulk.reset_ready()
        bulk.init()
        ids = record_fixtures.seed_accounts( [{"email": f"managed-observe-{i}@example.test", "access_token": "synthetic"} for i in range(3)])
        settings = catalog.capture_settings("plan_check")
        selection = bulk.create_selection(request_key="managed-observe-selection", source={"kind": "ids", "ids": ids},
            operation_key="plan_check", parameters={}, config_revision=settings["config_revision"], config_snapshot=settings["config_snapshot"])
        selected = freeze_account_selection(selection["id"])
        batch = bulk.create_batch(request_key="managed-observe-batch", selection_id=selection["id"],
            selection_revision=selected["selection_revision"], operation_key="plan_check", parameters={},
            config_revision=settings["config_revision"], max_concurrency=1)
        bulk.process_batch(batch["id"], adapters.submit_chunk)
        runs = fixture.managed_batch_runs(batch["id"])
        self.admit(runs[0])
        waiting = runs[1:]
        results = task_gateway.observe_operation_runs(waiting)
        self.assertEqual({("batch_capacity",)}, {item.blocked_by for item in results})
        for run in waiting:
            request = self.request(run["id"])
            self.assertIn({"kind": "batch", "key": f"operation:{batch['id']}", "limit": 1}, request["scopes"])

    def test_unchanged_observation_renews_periodically_without_replacing_request_identity(self):
        self.policy(GLOBAL_TASK_WORKERS=3)
        run = self.queued("plan_check")
        task_gateway.observe_operation_run(run)
        before = self.request(run["id"])
        fixture.age_execution_request(before["execution_key"])
        task_gateway.observe_operation_run(run)
        after = self.request(run["id"])
        self.assertEqual(before["created_at"], after["created_at"])
        self.assertEqual(before["blocked_by"], after["blocked_by"])
        self.assertGreater(after["seen_at"], before["seen_at"])


    def test_observed_type_wait_uses_free_global_budget_and_clears_after_owner_exits(self):
        self.policy(GLOBAL_TASK_WORKERS=3, ACCOUNT_PLAN_CHECK_WORKERS=1)
        active = self.admit(self.queued("plan_check"))
        waiting = self.queued("plan_check")
        self.dispatch_full(("plan_check",))
        self.assertEqual(["type_capacity"], self.request(waiting["id"])["blocked_by"])
        self.assertEqual(1, concurrency.get_concurrency_status()["global"]["occupied"])
        self._release_contexts([active])
        # 即使下个观察周期尚未开始，API 不可继续展示已经消退的类型满额。
        self.assertEqual([], store.get_run(waiting["id"])["admission_wait_reasons"])
        status = concurrency.get_concurrency_status()
        plan = next(row for row in status["types"] if row["key"] == "plan_check")
        self.assertNotIn("type_capacity", plan["blocked_by"])
        self.dispatch_full(("plan_check",))
        self.assertEqual(["executor_capacity"], self.request(waiting["id"])["blocked_by"])
        self.assertNotIn("global_capacity", self.request(waiting["id"])["blocked_by"])
        self.admit(store.get_run(waiting["id"]))
        self.assertIsNone(self.request(waiting["id"]))

    def test_observation_neither_moves_cursor_nor_enters_other_process_fairness(self):
        self.policy(GLOBAL_TASK_WORKERS=3)
        observed = self.queued("live_check")
        self.dispatch_full(("live_check",))
        self.assertEqual(["executor_capacity"], self.request(observed["id"])["blocked_by"])
        # 首轮按类型名称 live_check 在 plan_check 前；观察记录不能截走实际准入机会。
        self.admit(self.queued("plan_check"))

    def test_observing_a_snapshot_after_another_process_admitted_it_does_not_create_false_wait(self):
        self.policy(GLOBAL_TASK_WORKERS=3)
        stale = self.queued("plan_check")
        self.admit(stale)
        cursor = permits.dispatch_cursor()
        observed = task_gateway.observe_operation_run(stale)
        self.assertEqual(("execution_active",), observed.blocked_by)
        self.assertIsNone(self.request(stale["id"]))
        self.assertEqual(cursor, permits.dispatch_cursor())
        plan = next(row for row in concurrency.get_concurrency_status()["types"] if row["key"] == "plan_check")
        self.assertEqual([], plan["blocked_by"])

    def test_observer_never_rewrites_another_process_actual_fairness_request_or_claim_blocker(self):
        self.policy(GLOBAL_TASK_WORKERS=3)
        waiting = self.queued("plan_check")

        def account_busy(conn, execution_id):
            raise permits.ClaimUnavailable("account_busy")

        real = concurrency.try_admit_and_claim(execution_key=f"operation_run:{waiting['id']}", task_type="plan_check", claim=account_busy)
        self.assertEqual(("account_busy",), real.blocked_by)
        before = self.request(waiting["id"])
        self.assertFalse(before["observed_only"])
        task_gateway.observe_operation_run(waiting)
        self.assertEqual(before, self.request(waiting["id"]))
        self.assertEqual([{"code": "account_busy"}],store.get_run(waiting["id"])["admission_wait_reasons"])
        plan = next(row for row in concurrency.get_concurrency_status()["types"] if row["key"] == "plan_check")
        self.assertIn("account_busy",plan["blocked_by"])

    def test_unattempted_registration_queue_shows_current_capacity_without_lock_or_writes(self):
        self.policy(GLOBAL_TASK_WORKERS=1, REGISTRATION_PROTO2_WORKERS=1)
        admitted = concurrency.try_admit_and_claim(
            execution_key="registration_job:active", task_type="registration_proto2",
            batch_key="registration:容量观察", batch_limit=1,
            claim=lambda _conn, execution_id: {"execution_id": execution_id},
        )
        self.assertTrue(admitted.admitted)
        self.contexts.append(admitted.context)
        waiting_id = record_fixtures.create_registration_job( {
            "status": "pending", "job_type": "registration", "batch_id": "容量观察", "batch_workers": 1,
            "config_snapshot": {"registration_driver": "protocol_oss_2"},
        })
        with patch.object(permits, "admission_lock", side_effect=AssertionError("状态查询不应争抢准入锁")):
            status = concurrency.get_concurrency_status()
        proto = next(row for row in status["types"] if row["key"] == "registration_proto2")
        self.assertEqual(1, proto["queued"])
        self.assertEqual({"global_capacity", "type_capacity", "batch_capacity"}, set(proto["blocked_by"]))
        self.assertEqual(0, fixture.execution_request_count())
        self.assertEqual("pending", record_fixtures.snapshot_registration_job( waiting_id)["status"])
        self.policy(GLOBAL_TASK_WORKERS=2, REGISTRATION_PROTO2_WORKERS=2)
        proto = next(row for row in concurrency.get_concurrency_status()["types"] if row["key"] == "registration_proto2")
        self.assertEqual(["batch_capacity"], proto["blocked_by"])
        concurrency.release_execution(admitted.context)
        proto = next(row for row in concurrency.get_concurrency_status()["types"] if row["key"] == "registration_proto2")
        self.assertEqual([], proto["blocked_by"])

    def test_unattempted_registration_waits_clear_on_policy_increase_or_queue_removal(self):
        self.policy(GLOBAL_TASK_WORKERS=1, REGISTRATION_PROTO2_WORKERS=1)
        admitted = concurrency.try_admit_and_claim(
            execution_key="registration_job:active", task_type="registration_proto2",
            batch_key="registration:另一批次", batch_limit=1,
            claim=lambda _conn, execution_id: {"execution_id": execution_id},
        )
        self.assertTrue(admitted.admitted)
        self.contexts.append(admitted.context)
        waiting_id = record_fixtures.create_registration_job( {
            "status": "pending", "job_type": "registration", "batch_id": "未执行批次", "batch_workers": 1,
            "config_snapshot": {"registration_driver": "protocol_oss_2"},
        })
        proto = next(row for row in concurrency.get_concurrency_status()["types"] if row["key"] == "registration_proto2")
        self.assertEqual({"global_capacity", "type_capacity"}, set(proto["blocked_by"]))
        self.policy(GLOBAL_TASK_WORKERS=2, REGISTRATION_PROTO2_WORKERS=2)
        proto = next(row for row in concurrency.get_concurrency_status()["types"] if row["key"] == "registration_proto2")
        self.assertEqual([], proto["blocked_by"])
        self.policy(GLOBAL_TASK_WORKERS=1, REGISTRATION_PROTO2_WORKERS=1)
        record_fixtures.update_registration_job( waiting_id, {"status": "cancelled"})
        proto = next(row for row in concurrency.get_concurrency_status()["types"] if row["key"] == "registration_proto2")
        self.assertEqual(0, proto["queued"])
        self.assertEqual([], proto["blocked_by"])

    def test_loop_waits_for_the_poll_interval_after_full_carrier_observation(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        self.admit(self.queued("live_check"))
        self.queued("plan_check")
        full = SimpleNamespace(available_slots=lambda: 0, try_submit=Mock())
        wake = Mock()

        def wait_for_next_tick(interval):
            self.assertGreaterEqual(interval, .05)
            operation_run_dispatcher._RUN_DISPATCH_STOP.set()

        wake.wait.side_effect = wait_for_next_tick
        handlers = {"plan_check": (Mock(), ("native_operations",))}
        operation_run_dispatcher._RUN_DISPATCH_STOP.clear()
        try:
            with patch.object(task_gateway, "_executor", return_value=full), patch.dict(
                task_gateway._DISPATCH_HANDLERS, handlers, clear=True
            ), patch.object(operation_run_dispatcher, "_RUN_DISPATCH_WAKE", wake), patch.object(
                operation_run_dispatcher, "_recover_stale_runtime_runs_if_due"
            ):
                task_gateway._run_dispatch_loop()
            wake.wait.assert_called_once()
            wake.set.assert_not_called()
        finally:
            operation_run_dispatcher._RUN_DISPATCH_STOP.clear()
