"""真实 PostgreSQL 覆盖统一重试波次与旧单项反向锁顺序的并发。"""
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from core.operations import task_center_retry_wave, task_gateway
from core.storage.operations import legacy_task_store, store
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import operations_retry_wave_locks as fixture


class TaskCenterRetryWaveLockTests(PostgresTestCase):
    def setUp(self):
        store.reset_ready()
        store.init()
        self.enterContext(patch.object(legacy_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(legacy_task_store, "_READY_KEY", ""))
        legacy_task_store.init()
        record_fixtures.seed_accounts([
            {"id": number, "email": f"wave-lock-{number}@example.test",
             "access_token": "isolated-access", "status": "success"}
            for number in (1, 2)
        ])
        task_gateway.register_operation_actions("wave_locks_native",
            retry_handler=task_gateway.default_operation_retry, source_systems=("native_operations",))
        self.notify = self.enterContext(patch.object(task_gateway, "notify_dispatch"))

    def test_single_account_then_parent_run_does_not_deadlock_mixed_retry_wave(self):
        parent, child, legacy = fixture.create_failed_mixed_targets()
        targets = store.get_action_tasks_many([child["id"], legacy["id"]])
        before = fixture.retry_facts_snapshot()
        race = fixture.RetryWaveLockRace(parent["run"]["id"])

        with race.observing(), ThreadPoolExecutor(
                max_workers=1, thread_name_prefix="single-retry") as pool:
            single = pool.submit(race.single_retry_order)
            self.assertTrue(race.account_locked.wait(10))
            try:
                replies = task_center_retry_wave.accept_retries(targets)
            finally:
                race.unblock()
            self.assertEqual(single.result(timeout=10), parent["run"]["id"])
        self.assertTrue(race.wave_lock_count)
        self.assertEqual(race.database_lock_failures, [], "批量入口不能靠数据库死锁检测或超时恢复")
        self.assertEqual(set(replies), {child["id"], legacy["id"]})
        statuses = [replies[task_id][1] for task_id in (child["id"], legacy["id"])]
        self.assertIn(statuses, ([202, 202], [503, 503]))
        if statuses == [503, 503]:
            self.assertEqual(fixture.retry_facts_snapshot(), before)
            self.notify.assert_not_called()
        else:
            self.assertTrue(all(payload["accepted"] for payload, _ in replies.values()))
            self.assertNotEqual(store.get_task(child["id"], include_events=False)["last_run_id"],
                                child["run"]["id"])
            self.assertEqual(record_fixtures.snapshot_account(2)["plan_check_status"], "queued")
            self.notify.assert_called_once()
