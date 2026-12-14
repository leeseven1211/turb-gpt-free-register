from __future__ import annotations
import json
import threading
from core.storage import postgres as pg, registration
from core.storage.registration import jobs
from tests.storage_support import account_record_fixtures
from tests.storage_support import password_recovery_store_password_recovery_store_cases2_scenario
from tests.storage_support import password_recovery_store_password_recovery_store_cases2_nested_observations1
from tests.storage_support import password_recovery_store_password_recovery_store_cases2_nested_scenario

"""密码恢复凭据与事务边界的真实隔离 PostgreSQL 验证。"""



class Password_Recovery_StoreCases2:
    def test_prepare_once_keeps_current_credentials_and_ciphertext_private(self):
        calls = []
        def candidate():
            calls.append(1)
            return "New-login-2"
        cp = self.store.prepare_password_recovery(**self.owner, candidate_factory=candidate)
        repeated = self.store.prepare_password_recovery(**self.owner, candidate_factory=candidate)
        self.assertEqual(cp.recovery_id, repeated.recovery_id)
        self.assertEqual([1], calls)
        self.assertEqual("prepared", cp.state)
        self.assertEqual("Old-login-1", self._private()["password"])
        self.assertIn("Old-login-1", account_record_fixtures.snapshot_account(self.account_id)["extra_json"])
        for secret in ("Old-login-1", "New-login-2"):
            self.assertNotIn(secret, repr(cp))
            observed_1 = password_recovery_store_password_recovery_store_cases2_nested_observations1.prepare_once_keeps_current_credentials_and_ciphertext_private_observations_2()
            self.assertNotIn(secret, observed_1)
            self.assertNotIn(secret, json.dumps(registration.get_attempt(self.attempt_id)))
        self.assertEqual(cp.password, self.store.get_password_recovery(cp.recovery_id, **self.owner).password)

    def test_concurrent_prepare_generates_one_candidate(self):
        self.store.init()
        values, calls, failures = [], [], []
        def prepare():
            try:
                values.append(self.store.prepare_password_recovery(**self.owner, candidate_factory=lambda: calls.append(1) or "New-login-2"))
            except Exception as exc:
                failures.append(type(exc).__name__)
        threads = [threading.Thread(target=prepare) for _ in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=15)
        self.assertEqual([], failures)
        self.assertEqual(4, len(values))
        self.assertEqual([1], calls)
        self.assertEqual(1, len({cp.recovery_id for cp in values}))

    def test_wrong_email_execution_mapping_and_version_are_rejected(self):
        cp = self._prepare()
        for changes in ({"email": "other@example.test"}, {"operation_execution_id": "stale"},
                        {"registration_execution_id": "stale"}, {"registration_run_id": 999999}):
            with self.subTest(changes=changes), self.assertRaises(self.store.PasswordRecoveryError):
                self.store.get_password_recovery(cp.recovery_id, **{**self.owner, **changes})
        with self.assertRaisesRegex(self.store.PasswordRecoveryError, "version_conflict"):
            self._transition(cp, "started", version=cp.version + 1)
        password_recovery_store_password_recovery_store_cases2_scenario.wrong_email_execution_mapping_and_version_are_rejected_database_4(self.owner)
        with self.assertRaises(self.store.PasswordRecoveryError):
            self.store.get_password_recovery(cp.recovery_id, **self.owner)

    def test_resume_takes_over_finished_execution_and_rejects_old_worker(self):
        cp = self._transition(self._prepare(), "started")
        cp = self._transition(cp, "unknown")
        old_owner = self.owner
        self.assertEqual(cp.recovery_id, self.store.resume_password_recovery(**old_owner).recovery_id)
        password_recovery_store_password_recovery_store_cases2_scenario.resume_takes_over_finished_execution_and_rejects_old_worker_database_5(old_owner)
        old_run = registration.get_run(old_owner["registration_run_id"])
        jobs.update_job(int(old_run["job_id"]), status="interrupted")
        self.owner = self._registration_owner()
        recovered = self.store.resume_password_recovery(**self.owner)
        self.assertEqual(cp.recovery_id, recovered.recovery_id)
        self.assertEqual("New-login-2", recovered.password)
        self.assertEqual("unknown", recovered.state)
        self.assertGreater(recovered.version, cp.version)
        for action in (lambda: self.store.get_password_recovery(cp.recovery_id, **old_owner),
                       lambda: self._transition(cp, "confirmed", owner=old_owner, confirmation="candidate_login")):
            with self.assertRaises(self.store.PasswordRecoveryError):
                action()

    def test_active_owner_prevents_takeover(self):
        cp = self._prepare()
        new_owner = self._manual_owner()
        with self.assertRaisesRegex(self.store.PasswordRecoveryError, "owner_active"):
            self.store.resume_password_recovery(**new_owner)
        self.assertEqual(cp.version, self.store.get_password_recovery(cp.recovery_id, **self.owner).version)

    def test_manual_requires_current_account_lease(self):
        owner = self._manual_owner()
        cp = self._prepare(owner)
        for token in (None, "wrong"):
            with self.assertRaisesRegex(self.store.PasswordRecoveryError, "lease"):
                self.store.get_password_recovery(cp.recovery_id, **{**owner, "operation_lease_token": token})
        password_recovery_store_password_recovery_store_cases2_scenario.manual_requires_current_account_lease_database_4()
        with self.assertRaisesRegex(self.store.PasswordRecoveryError, "lease"):
            self._transition(cp, "started", owner)

    def test_confirm_atomically_updates_matching_attempt_and_preserves_other_fields(self):
        checkpoint_before = registration.get_attempt(self.attempt_id)["checkpoint"]
        cp = self._transition(self._prepare(), "started")
        account_record_fixtures.update_account(self.account_id, {"current_plan_type": "pro", "note": "并发套餐更新"})
        confirmed = self._transition(cp, "confirmed", confirmation="password_change_response")
        account = account_record_fixtures.snapshot_account(self.account_id)
        self.assertEqual("New-login-2", json.loads(account["extra_json"])["account_password"])
        self.assertEqual("retained-token", account["access_token"])
        self.assertEqual("mail-password", account["password"])
        self.assertEqual("pro", account["current_plan_type"])
        self.assertEqual("active", account["account_status"])
        self.assertEqual("并发套餐更新", account["note"])
        self.assertEqual("保留", json.loads(account["extra_json"])["unrelated"])
        self.assertEqual("New-login-2", self._private()["password"])
        self.assertEqual(42, self._private()["preserve"])
        self.assertEqual(checkpoint_before, registration.get_attempt(self.attempt_id)["checkpoint"])
        self.assertEqual("Old-login-1", confirmed.old_password)
        self.assertEqual(confirmed, self._transition(cp, "confirmed", confirmation="password_change_response"))
        self.assertIsNone(self.store.resume_password_recovery(**self.owner))

    def test_manual_confirmation_also_updates_original_linked_attempt(self):
        owner = self._manual_owner()
        cp = self._transition(self._prepare(owner), "started", owner)
        self._transition(cp, "confirmed", owner, "candidate_login")
        self.assertEqual("New-login-2", self._private()["password"])

    def test_confirm_accepts_candidate_already_applied_to_either_local_record(self):
        cp = self._transition(self._prepare(), "started")
        cp = self._transition(cp, "unknown")
        account_record_fixtures.update_account(self.account_id, {"extra_json": json.dumps({"account_password": "New-login-2"})})
        confirmed = self._transition(cp, "confirmed", confirmation="candidate_login")
        self.assertEqual("confirmed", confirmed.state)
        self.assertEqual("New-login-2", self._private()["password"])

    def test_confirm_accepts_attempt_already_applied_candidate(self):
        cp = self._transition(self._prepare(), "started")
        password_recovery_store_password_recovery_store_cases2_scenario.confirm_accepts_attempt_already_applied_candidate_database_2(self.attempt_id)
        self._transition(cp, "confirmed", confirmation="candidate_login")
        self.assertEqual("New-login-2", json.loads(account_record_fixtures.snapshot_account(self.account_id)["extra_json"])["account_password"])

    def test_registration_task_nullable_account_uses_exact_job_attempt_mapping(self):
        password_recovery_store_password_recovery_store_cases2_nested_scenario.registration_task_nullable_account_uses_exact_job_attempt_mapping_database_3(self.owner)
        cp = self._prepare()
        self.assertEqual(self.account_id, cp.account_id)
        password_recovery_store_password_recovery_store_cases2_scenario.registration_task_nullable_account_uses_exact_job_attempt_mapping_database_4(self.owner)
        with self.assertRaises(self.store.PasswordRecoveryError):
            self.store.get_password_recovery(cp.recovery_id, **self.owner)

    def test_confirmation_waits_for_attempt_before_taking_account_lock(self):
        cp = self._transition(self._prepare(), "started")
        entered, finished = threading.Event(), threading.Event()
        errors = []
        def confirm():
            entered.set()
            try:
                self._transition(cp, "confirmed", confirmation="candidate_login")
            except Exception as exc:
                errors.append(type(exc).__name__)
            finally:
                finished.set()
        with pg.connect(row_factory=__import__('psycopg').rows.dict_row) as conn, conn.cursor() as cur:
            cur.execute("SET LOCAL lock_timeout='800ms'")
            cur.execute(f"SELECT id FROM {pg.qualified('registration_attempts')} WHERE id=%s FOR UPDATE", (self.attempt_id,))
            thread = threading.Thread(target=confirm)
            thread.start()
            self.assertTrue(entered.wait(timeout=2))
            # 等待该事务真正阻塞在 Attempt，避免仅以线程启动时点判断锁序。
            with pg.connect() as observer, observer.cursor() as watching:
                for _ in range(100):
                    watching.execute("SELECT COUNT(*) FROM pg_stat_activity WHERE datname=current_database() AND wait_event_type='Lock' AND query LIKE %s",
                                     (f'%"{self.schema}".%',))
                    if watching.fetchone()[0]:
                        break
                    threading.Event().wait(0.01)
                else:
                    self.fail("确认事务未进入等待锁状态")
            try:
                cur.execute(f"SELECT id FROM {pg.qualified('registered_accounts')} WHERE id=%s FOR UPDATE", (self.account_id,))
            except Exception as exc:
                self.fail(f"确认事务与原密码存储锁序反向：{type(exc).__name__}")
        self.assertTrue(finished.wait(timeout=5))
        thread.join(timeout=5)
        self.assertEqual([], errors)

    def test_confirmation_does_not_reverse_finish_run_lock_order(self):
        cp = self._transition(self._prepare(), "started")
        done = threading.Event()
        failures = []
        def confirm():
            try:
                self._transition(cp, "confirmed", confirmation="candidate_login")
            except Exception as exc:
                failures.append(type(exc).__name__)
            finally:
                done.set()
        thread = threading.Thread(target=confirm)
        try:
            # finish_run 先持有 Run，再更新 Attempt；恢复流程不能反向等候该 Run。
            with pg.connect() as conn, conn.cursor() as cur:
                cur.execute(f"SELECT id FROM {pg.qualified('registration_runs')} WHERE id=%s FOR UPDATE", (self.owner["registration_run_id"],))
                thread.start()
                self.assertTrue(done.wait(timeout=3), "恢复确认反向锁定了 RegistrationRun")
                cur.execute(f"UPDATE {pg.qualified('registration_attempts')} SET active_execution_id=NULL WHERE id=%s", (self.attempt_id,))
        finally:
            thread.join(timeout=5)
        self.assertEqual([], failures)

    def test_password_conflict_preserves_pending_record_and_both_local_values(self):
        cp = self._transition(self._prepare(), "started")
        account_record_fixtures.update_account(self.account_id, {"extra_json": json.dumps({"account_password": "Other-password-3"})})
        with self.assertRaisesRegex(self.store.PasswordRecoveryError, "password_conflict"):
            self._transition(cp, "confirmed", confirmation="candidate_login")
        self.assertEqual("started", self.store.get_password_recovery(cp.recovery_id, **self.owner).state)
        self.assertEqual("Old-login-1", self._private()["password"])
        self.assertEqual("Other-password-3", json.loads(account_record_fixtures.snapshot_account(self.account_id)["extra_json"])["account_password"])

    def test_attempt_password_conflict_rolls_back_account_and_recovery(self):
        cp = self._transition(self._prepare(), "started")
        password_recovery_store_password_recovery_store_cases2_scenario.attempt_password_conflict_rolls_back_account_and_recovery_database_2(self.attempt_id)
        with self.assertRaisesRegex(self.store.PasswordRecoveryError, "password_conflict"):
            self._transition(cp, "confirmed", confirmation="candidate_login")
        self.assertEqual("Old-login-1", json.loads(account_record_fixtures.snapshot_account(self.account_id)["extra_json"])["account_password"])
        self.assertEqual("started", self.store.get_password_recovery(cp.recovery_id, **self.owner).state)

    def test_password_change_after_prepare_stops_before_dispatch(self):
        cp = self._prepare()
        account_record_fixtures.update_account(self.account_id, {"extra_json": json.dumps({"account_password": "Other-password-3"})})
        for action in (lambda: self._prepare(), lambda: self.store.resume_password_recovery(**self.owner),
                       lambda: self._transition(cp, "started")):
            with self.assertRaisesRegex(self.store.PasswordRecoveryError, "password_conflict"):
                action()

    def test_manual_prepare_checks_original_attempt_before_generating_candidate(self):
        owner = self._manual_owner()
        password_recovery_store_password_recovery_store_cases2_scenario.manual_prepare_checks_original_attempt_before_generating_candidate_database_2(self.attempt_id)
        calls = []
        with self.assertRaisesRegex(self.store.PasswordRecoveryError, "password_conflict"):
            self.store.prepare_password_recovery(**owner, candidate_factory=lambda: calls.append(1) or "candidate")
        self.assertEqual([], calls)

    def test_registration_job_replaced_execution_cannot_access_checkpoint(self):
        cp = self._prepare()
        password_recovery_store_password_recovery_store_cases2_scenario.registration_job_replaced_execution_cannot_access_checkpoint_database_2(self.owner)
        with self.assertRaises(self.store.PasswordRecoveryError):
            self.store.get_password_recovery(cp.recovery_id, **self.owner)
