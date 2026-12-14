"""结算许可预留、候选过滤和执行身份。"""
from __future__ import annotations
from contextlib import ExitStack, contextmanager, nullcontext
from types import SimpleNamespace
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from core.operations import concurrency, concurrency_policy, permit_lifecycle, settlement
from core.storage.operations import permits
from tests.operations.support_settlement_permits import _AdmissionDatabase, SettlementPermitFixture


class SettlementPermitTests(SettlementPermitFixture):
    def test_ticket_has_complete_original_identity_and_is_immutable(self):
        result, database = self.admit()
        ticket = result["settlement_ticket"]
        self.assertTrue(database.claimed_before_insert)
        self.assertEqual("task-original", database.ticket["task_uuid"])
        self.assertEqual("run-original", database.ticket["run_uuid"])
        self.assertEqual("execution-original", database.ticket["execution_id"])
        self.assertEqual(result["permit_id"], database.ticket["permit_id"])
        with self.assertRaises(TypeError):
            ticket["owner"]["pid"] = 999
        self.assertNotIn("postgresql://", str(database.ticket))

    def test_caller_metadata_cannot_tag_a_legacy_nonparticipant(self):
        result, database = self.admit("registration_job:7", metadata={"settlement_ticket": {"ticket_id": "injected"}})
        self.assertIsNone(result["settlement_ticket"])
        self.assertIsNone(database.ticket)

    def test_admission_cannot_move_permit_after_claim_changes_environment(self):
        database = _AdmissionDatabase()
        schema = ["permit_original"]
        url = ["postgresql://offline/original"]
        def claim(conn, execution_id):
            database.claimed = True
            schema[0] = "permit_changed"
            url[0] = "postgresql://offline/changed"
            return {"id": 7, "task_id": 3, "task_uuid": "task-original", "run_uuid": "run-original"}
        with patch.object(permits.postgres, "schema_name", side_effect=lambda: schema[0]), \
                patch.object(permits.postgres, "database_url", side_effect=lambda: url[0]), \
                patch.object(permits.postgres, "connect", return_value=database), \
                patch.object(permits, "ensure_tables"):
            result = permits.try_admit(
                execution_key="operation_run:7", task_type="plan_check", execution_id="execution-original", run_id=7,
                batch_key="", owner={"pid": 101}, metadata={}, policy=lambda conn: ([], 11, []), claim=claim,
            )
        insert_queries = [query for query, _ in database.queries if "INSERT INTO" in query and "operation_execution_permits" in query]
        self.assertEqual(1, len(insert_queries))
        self.assertIn('permit_original.operation_execution_permits', insert_queries[0].replace('"', ''))
        self.assertEqual("permit_original", result["settlement_domain"].permit_schema)
        from core.storage.database_identity import resolve_database
        self.assertEqual("postgresql://offline/original", resolve_database(result["settlement_domain"].database_url))

    def test_exhausted_responsibility_capacity_blocks_before_database_claim(self):
        claims = []
        @contextmanager
        def reservation():
            yield False
        def admit(**kwargs):
            claims.append(kwargs)
            return {"blocked_by": []}
        with patch("core.runtime.execution_access.execution_allowed", return_value=True), \
                patch.object(settlement, "reserve_admission", reservation, create=True), \
                patch.object(permits, "current_owner", return_value={"pid": 101}), \
                patch.object(permits, "try_admit", side_effect=admit):
            result = concurrency.try_admit_and_claim(execution_key="operation_run:7", task_type="plan_check",
                                                     claim=lambda conn, execution_id: {})
        self.assertEqual([], claims)
        self.assertEqual(("settlement_capacity",), result.blocked_by)

    def test_candidate_scope_denial_precedes_all_claim_callbacks(self):
        for key, kind in (("operation_run:7", "plan_check"), ("registration_job:7", "registration_roxy"),
                          ("legacy:7", "maintenance_check")):
            with self.subTest(key=key), ExitStack() as stack:
                database = _AdmissionDatabase()
                classification = concurrency.resolve_admission_class(kind)
                values = {"GLOBAL_TASK_WORKERS": 3, classification.config_key: 2}
                account_scope = {"kind": "account", "key": "11:family", "limit": 1}
                stack.enter_context(patch.object(concurrency_policy, "_policy", return_value=(values, 1, False)))
                stack.enter_context(patch.object(permits, "current_owner", return_value={"pid": 101}))
                stack.enter_context(patch.object(permits.postgres, "connect", return_value=database))
                stack.enter_context(patch.object(permits, "ensure_tables"))
                # 此场景已有结算容量；即将核验的是数据库事务内的候选作用域。
                reserve = stack.enter_context(
                    patch.object(settlement, "reserve_admission", return_value=nullcontext(True)))
                check = stack.enter_context(patch.object(settlement, "claim_allowed", return_value=False))

                capabilities = []
                def extra_scopes(conn):
                    from core.storage.operations.admission_work import AdmissionWork
                    self.assertIsInstance(conn, AdmissionWork)
                    self.assertFalse(hasattr(conn, "cursor"))
                    capabilities.append(conn)
                    return [account_scope]

                result = concurrency.try_admit_and_claim(execution_key=key, task_type=kind,
                    claim=lambda *_: self.fail("候选已被拒绝，不能执行业务领取"), extra_scopes=extra_scopes)
                self.assertEqual(("account_busy",), result.blocked_by)
                if key == "operation_run:7":
                    reserve.assert_called_once_with()
                else:
                    reserve.assert_not_called()
                check.assert_called_once_with(key, [
                    {"kind": "global", "key": "deployment", "limit": 3},
                    {"kind": "type", "key": kind, "limit": 2}, account_scope,
                ], conn=capabilities[0])

    def test_owner_probe_retry_detects_inflight_nonparticipating_claim(self):
        from core.runtime.context import AdmissionGate

        gate = AdmissionGate()
        gate.unblock("startup")
        claim_started = threading.Event()
        finish_claim = threading.Event()

        def claim(_conn, _execution_id):
            claim_started.set()
            if not finish_claim.wait(1):
                raise AssertionError("did not release claim")
            return {"id": 1}

        def admit(**kwargs):
            claimed = kwargs["claim"](object(), kwargs["execution_id"])
            return {"blocked_by": ["not_claimable"]} if claimed is None else {
                "permit_id": "permit-created", "claimed_run": claimed, "policy_revision": 1,
            }

        with ThreadPoolExecutor(max_workers=1) as pool, \
                patch("core.runtime.execution_access.execution_allowed", gate.is_open), \
                patch.object(permits, "current_owner", return_value={"pid": 101}), \
                patch.object(permits, "try_admit", side_effect=admit):
            task = pool.submit(concurrency.try_admit_and_claim, execution_key="butler-import:1:1",
                               task_type="email_import", claim=claim)
            try:
                self.assertTrue(claim_started.wait(1))
                gate.block("owner_probe_paused")
                self.assertFalse(concurrency.idle_for_owner_retry())
                self.assertFalse(concurrency.stop_release_runtime(time.monotonic()))
                self.assertEqual(1, concurrency.active_admissions())
            finally:
                finish_claim.set()
            result = task.result(timeout=1)
        self.assertFalse(result.admitted)
        self.assertTrue(concurrency.idle_for_owner_retry())
        self.assertEqual(0, concurrency.active_admissions())

    def test_owner_probe_retry_detects_nonparticipating_permit_until_release(self):
        admitted = {"permit_id": "handoff-permit", "claimed_run": {"id": 1}, "policy_revision": 1}
        with patch("core.runtime.execution_access.execution_allowed", return_value=True), \
                patch("core.runtime.process.get_runtime_context", return_value=SimpleNamespace(mode="worker")), \
                patch.object(permits, "current_owner", return_value={"pid": 101}), \
                patch.object(permits, "try_admit", return_value=admitted), \
                patch.object(permit_lifecycle, "release_permit", return_value=True):
            result = concurrency.try_admit_and_claim(execution_key="operation_dependency:1",
                                                     task_type="account_setup_retry", claim=lambda *_: {"id": 1})
            self.assertTrue(result.admitted)
            try:
                self.assertFalse(concurrency.idle_for_owner_retry())
                self.assertFalse(concurrency.stop_release_runtime(time.monotonic()))
                self.assertEqual(1, concurrency.active_admissions())
            finally:
                self.assertTrue(concurrency.release_execution(result.context))
        self.assertTrue(concurrency.idle_for_owner_retry())
        self.assertEqual(0, concurrency.active_admissions())

    def test_postcommit_registration_failure_preserves_exact_context_and_stops_admission(self):
        @contextmanager
        def reservation():
            yield True
        # This test starts after reservation and database admission succeeded.
        domain = SimpleNamespace(database_url="postgresql://offline/original", permit_schema="permit_original",
                                 operation_schema="operation_original", domain_id="domain-original")
        admitted = {"permit_id": "permit-original", "claimed_run": {"id": 7}, "policy_revision": 11,
                    "settlement_ticket": {"permit_id": "permit-original", "execution_id": "execution-original"},
                    "settlement_domain": domain}
        with patch("core.runtime.execution_access.execution_allowed", return_value=True), \
                patch.object(settlement, "reserve_admission", reservation), \
                patch("core.runtime.process.get_runtime_context", return_value=None), \
                patch.object(permits, "current_owner", return_value={"pid": 101}), \
                patch.object(permits, "try_admit", return_value=admitted), \
                patch.object(settlement, "register_execution", side_effect=RuntimeError("synthetic registration failure")):
            with self.assertRaises(concurrency.ConcurrencyStoreUnavailable) as error:
                concurrency.try_admit_and_claim(execution_key="operation_run:7", task_type="plan_check",
                                                execution_id="execution-original", claim=lambda conn, eid: {})
            context = error.exception.execution_context
            try:
                following = concurrency.try_admit_and_claim(execution_key="operation_run:8", task_type="plan_check",
                                                            claim=lambda conn, eid: {})
            except concurrency.ConcurrencyStoreUnavailable:
                following = concurrency.AdmissionResult(blocked_by=("reentered_database_claim",))
        self.assertEqual("permit-original", context.permit_id)
        from core.storage.database_identity import resolve_database
        self.assertEqual("postgresql://offline/original", resolve_database(context._domain_url))
        self.assertNotIn("postgresql://", str(context._domain_url))
        self.assertFalse(context.released)
        self.assertEqual(("settlement_registration",), following.blocked_by)

    def test_registration_failure_latch_blocks_clean_stop(self):
        permit_lifecycle._REGISTRATION_FAILED.set()
        self.assertFalse(concurrency.stop_release_runtime(time.monotonic()))
