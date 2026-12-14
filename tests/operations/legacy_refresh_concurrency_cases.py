"""LegacyCodexRefreshCollectionTests 的Concurrency回归场景。"""
from tests.storage_support import record_fixtures
from tests.storage_support import operations_legacy_refresh as fixture
from tests.storage_support import operations_legacy_retry_probe as probe


from tests.operations.support_legacy_refresh import _submit

class ConcurrencyLegacyCodexRefreshCollectionCases:
    def test_active_family_states_match_single_and_waiting_does_not_add_new_fence(self):
        statuses = ("queued", "running", "cancelling", "settling", "stopping", "waiting")
        fixture.create_active_family_states(statuses)
        replies = _submit(self.tasks(range(1, 7)), self.accounts())
        self.assertEqual([replies[index][1] for index in range(1001, 1007)], [409] * 5 + [202])


    def test_concurrent_manual_retries_for_same_account_create_one_run(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        gate = threading.Barrier(2)
        accounts = self.accounts()

        def submit():
            gate.wait(timeout=10)
            return _submit(self.tasks([1]), accounts)[1001]

        with ThreadPoolExecutor(max_workers=2) as pool:
            left, right = pool.submit(submit), pool.submit(submit)
            replies = [left.result(timeout=15), right.result(timeout=15)]
        self.assertCountEqual([reply[1] for reply in replies], [202, 409])
        accepted = next(reply[0] for reply in replies if reply[1] == 202)
        busy = next(reply[0] for reply in replies if reply[1] == 409)
        self.assertEqual(accepted["run_id"], busy["run_id"])


    def test_five_hundred_and_one_distinct_manual_retries_split_recordset_payloads(self):
        fixture.extend_refresh_accounts_to_501()
        accounts = self.accounts()
        with probe.recordset_payload_sizes() as payload_sizes:
            result = _submit(self.tasks(range(1, 502)), accounts)
        self.assertEqual(len(result), 501)
        self.assertEqual({status for _, status in result.values()}, {202})
        self.assertEqual(max(payload_sizes), 500)
        self.assertIn(1, payload_sizes)


    def test_case_insensitive_codex_asset_state_keeps_original_queued_projection(self):
        record_fixtures.update_account(1, {"codex_credential_state": "VALID", "codex_status": "failed"})
        record_fixtures.update_account(2, {"codex_credential_state": "", "codex_status": "SUCCESS"})
        result = _submit(self.tasks([1, 2]), self.accounts())
        self.assertEqual({status for _, status in result.values()}, {202})
        self.assertEqual(record_fixtures.snapshot_account(1)["codex_status"], "success")
        self.assertEqual(record_fixtures.snapshot_account(2)["codex_status"], "SUCCESS")


    def test_deactivated_marker_write_failure_keeps_rejection_and_other_valid_submissions(self):
        tasks = self.tasks([1, 3])
        tasks[1001]["result_summary"]["filename"] = "codex-legacy-refresh-2-free.json"
        record_fixtures.update_account(2, {"account_status": "deactivated"})
        accounts = self.accounts()
        with probe.fail_credential_marker_write():
            result = _submit(tasks, accounts)
        self.assertEqual(result[1001][0]["error_code"], "account_deactivated")
        self.assertEqual(result[1003][1], 202, result)


    def test_prepare_exposes_every_eligible_candidate_without_creating_runs(self):

        tasks = self.tasks([1, 2])
        tasks[1001]["result_summary"]["filename"] = "codex-legacy-refresh-2-free.json"
        accounts = self.accounts()
        with fixture.refresh_scope() as work:
            prepared = work.prepare(
                tasks, accounts, snapshot={"CODEX_REQUEST_TIMEOUT": 19, "config_snapshot_revision": 37})
            self.assertEqual(list(prepared["specs"]), [1001, 1002])
            self.assertEqual(prepared["replies"], {})
            self.assertEqual(
                [spec["account_id"] for spec in prepared["specs"].values()], [2, 2])
            self.assertEqual(
                [spec["resource_family"] for spec in prepared["specs"].values()],
                ["openai_interactive", "openai_interactive"])
            self.assertNotEqual(prepared["specs"][1001]["source_id"], prepared["specs"][1002]["source_id"])
            self.assertEqual(prepared["resolved"][1001]["email"], "legacy-refresh-2@example.test")
            self.assertEqual(prepared["resolved"][1001]["filename"], "codex-legacy-refresh-2-free.json")
            self.assertEqual(prepared["resolved"][1001]["config_snapshot_revision"], 37)
            self.assertEqual(work.run_count(), 0)
            self.assertIsNone(work.account_active_run(2))
