"""LegacyCodexRefreshCollectionTests 的Preparation回归场景。"""
from tests.storage_support import record_fixtures
from tests.storage_support import operations_legacy_refresh as fixture


class PreparationLegacyCodexRefreshCollectionCases:
    def test_caller_can_choose_winner_format_busy_and_rollback_entire_composition(self):
        from core.operations import task_center_legacy_codex_refresh as legacy

        tasks = self.tasks([1, 2])
        tasks[1002]["result_summary"]["filename"] = "codex-legacy-refresh-1-free.json"
        accounts = self.accounts()
        with self.assertRaisesRegex(RuntimeError, "isolated rollback"):
            with fixture.refresh_scope() as work:
                prepared = work.prepare( tasks, accounts)
                chosen = [prepared["specs"][1002]]
                created = work.create_selected_specs(chosen)
                work.project_prepared( chosen, created)
                receipt = created[0]
                replies = legacy.format_prepared(prepared, {
                    1001: {**receipt, "accepted": False, "busy": True},
                    1002: receipt,
                })
                self.assertEqual([replies[index][1] for index in tasks], [409, 202])
                self.assertEqual(replies[1001][0]["run_id"], receipt["run_id"])
                self.assertEqual(replies[1001][0]["task_id"], receipt["task_id"])
                self.assertEqual(replies[1001][0]["filename"], "codex-legacy-refresh-1-free.json")
                self.assertEqual(replies[1002][0]["config_snapshot_revision"], 31)
                self.assertEqual(replies[1002][0]["email"], "legacy-refresh-1@example.test")
                self.assertEqual(work.account_active_run(1), receipt["run_id"])
                raise RuntimeError("isolated rollback")
        self.assertEqual(fixture.task_and_run_counts(), (0, 0))
        self.assertIsNone(record_fixtures.snapshot_account(1).get("codex_active_run_id"))


    def test_preparation_sees_caller_uncommitted_deactivation_and_rolls_back_marker(self):

        tasks = self.tasks([1])
        tasks[1001]["result_summary"]["filename"] = "codex-legacy-refresh-2-free.json"
        accounts = self.accounts()
        with self.assertRaisesRegex(RuntimeError, "isolated rollback"):
            with fixture.refresh_scope() as work:
                work.deactivate_second_account()
                prepared = work.prepare( tasks, accounts)
                self.assertEqual(prepared["specs"], {})
                self.assertEqual(prepared["replies"][1001][1], 400)
                self.assertEqual(prepared["replies"][1001][0]["error_code"], "account_deactivated")
                self.assertEqual(work.second_credential_status(), "deactivated")
                raise RuntimeError("isolated rollback")
        credential = fixture.credential_for_filename("codex-legacy-refresh-2-free.json")
        self.assertNotEqual(credential.get("oauth_account_status"), "deactivated")


    def test_resolver_uses_actual_credential_email_without_creating_or_locking_runs(self):

        tasks = self.tasks([1, 3, 4])
        tasks[1001]["result_summary"]["filename"] = "codex-legacy-refresh-2-free.json"
        tasks[1003]["result_summary"]["filename"] = "../invalid"
        tasks[1004]["result_summary"]["filename"] = "codex-nonexistent-free.json"
        with fixture.refresh_scope() as work:
            self.assertEqual(work.resolve_account_ids( tasks), {2})
            self.assertEqual(fixture.account_lock_nowait(2), 2)


    def test_preparation_detects_changed_resolution_before_locking_new_account(self):
        from core.operations import task_center_legacy_codex_refresh as legacy

        tasks = self.tasks([1])
        accounts = self.accounts()
        with fixture.refresh_scope() as work:
            resolved = work.resolve_account_ids( tasks)
            self.assertEqual(resolved, {1})
            work.transfer_first_credential_to_second_account()
            with self.assertRaises(legacy.ResolvedAccountsChanged) as changed:
                work.prepare( tasks, accounts, locked_account_ids=resolved)
            self.assertEqual(changed.exception.unlocked_account_ids, {2})
            self.assertEqual(fixture.account_lock_nowait(2), 2)
            with self.assertRaises(legacy.ResolvedAccountsChanged):
                work.prepare( tasks, accounts, locked_account_ids=set())


    def test_missing_credential_email_cannot_bind_historical_empty_email_account(self):

        record_fixtures.create_account({"id": 99, "email": ""})
        fixture.update_credential('codex-legacy-refresh-1-free.json', {'email': '', 'content': {'access_token': 'isolated', 'refresh_token': 'isolated-refresh'}})
        accounts = self.accounts()
        with fixture.refresh_scope() as work:
            self.assertEqual(work.resolve_account_ids( self.tasks([1])), set())
            prepared = work.prepare( self.tasks([1]), accounts)
            self.assertEqual(prepared["specs"], {})
            self.assertEqual(prepared["replies"][1001][0]["error_code"], "account_reference_missing")
