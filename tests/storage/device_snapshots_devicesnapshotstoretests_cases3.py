"""DeviceSnapshotStoreTests 的分组测试；原测试类保留收集身份和生命周期。"""

import copy
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from tests.storage_support import record_fixtures
from tests.storage_support import device_snapshots_scenario
from tests.storage_support import device_snapshots_transaction_facts1


class DeviceSnapshotStoreTestsCases3:
    def test_caller_transaction_rollback_undoes_snapshot_without_implicit_commit(self):
        self.store.init()

        class AbortTransaction(Exception):
            pass

        with self.assertRaises(AbortTransaction):
            device_snapshots_transaction_facts1.caller_transaction_rollback_undoes_snapshot_without_implicit_commit_facts_3(
                AbortTransaction, self.account_id, self.email, self.snapshot
            )
        self.assertIsNone(self.store.load_registration_snapshot(self.account_id, self.email))

    def test_ciphertext_swapping_between_rows_or_accounts_is_rejected(self):
        first = self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        operation = copy.deepcopy(self.snapshot)
        operation.update(capture_kind="operation", operation="refresh_at")
        second = self.store.save_snapshot(self.account_id, self.email, operation)
        other = record_fixtures.create_account({"email": "other@example.test"})
        third = self.store.save_snapshot(other, "other@example.test", self.snapshot)
        device_snapshots_scenario.ciphertext_swapping_between_rows_or_accounts_is_rejected_database_7(
            first, second, third
        )
        self.assertIsNone(self.store.load_latest_operation_snapshot(self.account_id, self.email))
        self.assertIsNone(self.store.load_registration_snapshot(other, "other@example.test"))

    def test_parallel_registration_writes_keep_exactly_one_immutable_snapshot(self):
        self.store.init()
        barrier = Barrier(2)

        def save(screen):
            snapshot = copy.deepcopy(self.snapshot)
            snapshot["raw_payload"]["screen"] = screen
            barrier.wait(timeout=5)
            try:
                return self.store.save_snapshot(self.account_id, self.email, snapshot)["created"]
            except self.store.DeviceSnapshotConflict:
                return "conflict"

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(save, ("2560x1440", "1920x1080")))
        self.assertCountEqual([True, "conflict"], results)
        self.assertEqual(1, len(self.store.list_snapshot_metadata(self.account_id, self.email)))
