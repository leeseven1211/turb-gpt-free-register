"""Real PostgreSQL transaction scope for the opt-in plan-check JIT setting.

The observer reads the executing connection and then runs the original SQL.
No assertion relies on the presence or spelling of a SET statement.
"""
from __future__ import annotations
from core.storage.operations.bulk_selection_freeze import freeze_account_selection

from contextlib import contextmanager
from unittest.mock import patch

from tests.storage_support import plan_jit_session as sessions


from core.storage.operations import bulk, bulk_common as common, bulk_selections
from tests.bulk import test_plan_check_preflight_policy as policy_tests
from tests.support_pg import PostgresTestCase
from tests.storage_support import bulk_lifecycle_facts as lifecycle


class FreezeAborted(RuntimeError):
    pass


class PlanCheckPreflightJitTests(PostgresTestCase):
    account = policy_tests.PlanCheckPreflightPolicyTests.account
    selection = policy_tests.PlanCheckPreflightPolicyTests.selection
    rows = policy_tests.PlanCheckPreflightPolicyTests.rows

    def setUp(self):
        lifecycle.reset_bulk_readiness()
        lifecycle.initialize_bulk_store()

    @staticmethod
    def state(session):
        return session.state()

    @contextmanager
    def session(self, initial, *, plan_mode="auto"):
        def assert_idle(status):
            self.assertEqual(sessions.IDLE, status)
        with sessions.session(initial, plan_mode=plan_mode, assert_idle=assert_idle) as pair:
            yield pair

    def observe_target_writes(self, session, *, abort_after_write=False):
        return session.observe_writes(abort_after_write=abort_after_write)

    def assert_writes(self, observations, *, jit, pid):
        self.assertTrue(observations, "no actual target-writing statement was observed")
        self.assertTrue(all(before == after == {"jit": jit, "pid": pid}
                            for before, after in observations), observations)

    def assert_ready_targets(self, selected, ids, *, receipts):
        parent, targets = self.rows(selected)
        self.assertEqual("ready", parent["status"])
        self.assertEqual(ids, [target["target_id"] for target in targets])
        self.assertEqual(len(ids), parent["total_count"])
        if receipts:
            self.assertEqual({"ready": len(ids), "waiting_account": 0, "not_executable": 0},
                             parent["preflight_summary"])
            for target in targets:
                self.assertEqual("ready", target["match_evidence"]["preflight"]["status"])
                self.assertEqual(target["id"], target["match_evidence"]["preflight"]["target_id"])

    @staticmethod
    def prepared_counts(session):
        return session.prepared_counts()

    def test_opt_in_freeze_disables_jit_and_commit_restores_same_session(self):
        for initial in ("on", "off"):
            for plan_mode in ("auto", "force_generic_plan", "force_custom_plan"):
                with self.subTest(initial=initial, plan_mode=plan_mode):
                    ids = [self.account(f"jit-{initial}-{plan_mode}")]
                    selected = self.selection(ids)
                    with self.session(initial, plan_mode=plan_mode) as (conn, pid):
                        prepared_before = self.prepared_counts(conn)
                        conn.commit()
                        with self.observe_target_writes(conn) as observed:
                            result = freeze_account_selection(selected["id"], preflight_policy="plan_check_db_v1")
                        self.assertEqual("ready", result["state"])
                        self.assertEqual(sessions.IDLE, conn.transaction_status)
                        self.assert_writes(observed, jit="off", pid=pid)
                        self.assertEqual({"jit": initial, "pid": pid}, self.state(conn))
                        conn.commit()
                        # Reuse the same backend for a later unrelated query.
                        self.assertEqual({"jit": initial, "pid": pid}, self.state(conn))
                        prepared_after = self.prepared_counts(conn)
                        if plan_mode != "auto":
                            counter = "generic" if plan_mode == "force_generic_plan" else "custom"
                            self.assertGreater(prepared_after[counter], prepared_before[counter],
                                               (plan_mode, prepared_before, prepared_after))
                    self.assert_ready_targets(selected, ids, receipts=True)

    def test_sql_error_after_real_insert_rolls_back_data_and_local_setting(self):
        for initial in ("on", "off"):
            with self.subTest(initial=initial):
                selected = self.selection([self.account(f"rollback-{initial}")])
                before = self.rows(selected)
                with self.session(initial) as (conn, pid):
                    with self.observe_target_writes(conn, abort_after_write=True) as observed:
                        with self.assertRaises(sessions.DivisionByZero):
                            freeze_account_selection(selected["id"], preflight_policy="plan_check_db_v1")
                    self.assertEqual(sessions.IDLE, conn.transaction_status)
                    self.assert_writes(observed, jit="off", pid=pid)
                    self.assertEqual({"jit": initial, "pid": pid}, self.state(conn))
                self.assertEqual(before, self.rows(selected))

    def test_generic_other_operation_and_custom_callback_keep_session_setting(self):
        for initial in ("on", "off"):
            for operation, custom in (("plan_check", False), ("token_refresh", False), ("plan_check", True)):
                with self.subTest(initial=initial, operation=operation, custom=custom):
                    ids = [self.account(f"unchanged-{initial}-{operation}-{custom}")]
                    selected = self.selection(ids, operation=operation)
                    callback_states = []


                    with self.session(initial) as (conn, pid):
                        with self.observe_target_writes(conn) as observed:
                            freeze_account_selection(selected["id"], **({"preflight": conn.callback_receipts(callback_states)} if custom else {}))
                        self.assert_writes(observed, jit=initial, pid=pid)
                        self.assertEqual({"jit": initial, "pid": pid}, self.state(conn))
                        self.assertEqual([{"jit": initial, "pid": pid}] if custom else [], callback_states)
                    self.assert_ready_targets(selected, ids, receipts=custom)

    def test_unicode_policy_fallback_stays_local_to_opt_in_transaction(self):
        ids = [self.account("unicode-jit", email="\u212aelvin-jit@example.test")]
        selected = self.selection(ids)
        with self.session("on") as (conn, pid):
            with self.observe_target_writes(conn) as observed:
                freeze_account_selection(selected["id"], preflight_policy="plan_check_db_v1")
            # The unsupported fast path writes nothing, then the generic INSERT
            # and real Python receipts finish in this same opted-in transaction.
            self.assertEqual(2, len(observed))
            self.assert_writes(observed, jit="off", pid=pid)
            self.assertEqual({"jit": "on", "pid": pid}, self.state(conn))
        self.assert_ready_targets(selected, ids, receipts=True)

    def test_policy_operation_guard_rejects_without_persisted_changes(self):
        selected = self.selection([self.account("wrong-operation")], operation="token_refresh")
        before = self.rows(selected)
        with self.session("on") as (conn, pid):
            with self.assertRaises(common.BulkError) as error:
                freeze_account_selection(selected["id"], preflight_policy="plan_check_db_v1")
            self.assertEqual("preflight_policy_operation_mismatch", error.exception.code)
            self.assertEqual({"jit": "on", "pid": pid}, self.state(conn))
        self.assertEqual(before, self.rows(selected))

    def test_savepoint_restore_and_separate_backend_keep_settings_scoped(self):
        selected = self.selection([self.account("savepoint")])
        before = self.rows(selected)
        with self.session("on") as (conn, pid), sessions.separate_backend() as other:
            other_state = self.state(other)
            self.assertNotEqual(pid, other_state["pid"])
            self.assertEqual("on", other_state["jit"])


            with conn.transaction():
                self.assertEqual({"jit": "on", "pid": pid}, self.state(conn))
                with self.assertRaisesRegex(FreezeAborted, "before freeze"):
                    # This savepoint predates the production SET LOCAL.
                    with conn.transaction():
                        with conn.freeze_savepoint():
                            with self.observe_target_writes(conn) as observed:
                                freeze_account_selection(selected["id"], preflight_policy="plan_check_db_v1")
                        self.assert_writes(observed, jit="off", pid=pid)
                        self.assertEqual({"jit": "off", "pid": pid}, self.state(conn))
                        self.assertEqual(other_state, self.state(other))
                        self.assertEqual(1, conn.target_count(selected["id"]))

                        with self.assertRaisesRegex(FreezeAborted, "after freeze"):
                            # A newer savepoint must restore the established
                            # off setting, not the session's original on value.
                            with conn.transaction():
                                conn.enable_local_jit()
                                self.assertEqual({"jit": "on", "pid": pid}, self.state(conn))
                                raise FreezeAborted("after freeze")
                        self.assertEqual({"jit": "off", "pid": pid}, self.state(conn))
                        raise FreezeAborted("before freeze")
                self.assertEqual({"jit": "on", "pid": pid}, self.state(conn))
                self.assertEqual(other_state, self.state(other))
                self.assertEqual(0, conn.target_count(selected["id"]))
            self.assertEqual(sessions.IDLE, conn.transaction_status)
            self.assertEqual({"jit": "on", "pid": pid}, self.state(conn))
        self.assertEqual(before, self.rows(selected))
