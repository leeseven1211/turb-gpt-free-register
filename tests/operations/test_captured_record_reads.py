"""Captured business reads use initialized tables despite an unrelated ready cache."""
from tests.storage_support import internal_diagnostic_probes as probes
from contextlib import nullcontext
import os
from unittest import TestCase
from unittest.mock import MagicMock, patch
import uuid


from core.operations.settlement_contracts import SettlementDomain
from core.storage import postgres, records
from core.storage.operations import common, legacy_task_store, registration_completion, runtime, store
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import operations_captured_reads as fixture
from tests.storage_support import captured_orm_boundary as offline_orm


def account_row():
    return {
        "id": 7, "email": "captured@example.test", "deactivated": False,
        "plan_check_status": "success", "codex_status": "success",
        "data": {
            "access_token": "fixture-token",
            "totp_secret": "fixture-totp-secret",
            "extra_json": {"account_password": "fixture-confirmed", "account_password_state": "confirmed"},
        },
    }


def parent_row():
    return {
        "id": 22, "task_id": 11, "last_run_id": 22, "source_id": "10",
        "source_system": "registration_jobs", "run_uuid": "parent-run",
        "task_type": "registration_resume", "resolved_account_id": 7,
        "resolved_batch_id": None, "status": "waiting", "error_message": None,
        "data": {"completion_handoff": {"task_id": 33}}, "result_summary": {},
    }


def terminal_diagnostic_rows():
    run = {**parent_row(), "status": "success", "diagnostic_revision": 0}
    return [run, {"has_jobs": True, "has_accounts": True},
            {"relation": "registration_runs", "has_identity": True},
            {"token": "a" * 32, "task_type": "registration_resume", "attempt_id": None},
            {**run, "diagnostic_revision": 1}]


class CapturedRecordReadUnitTests(TestCase):
    domain = SettlementDomain("postgresql://unit.invalid/not-contacted",
                              "test_captured_operation", "test_captured_business", "offline-domain")

    def setUp(self):
        self.enterContext(offline_orm.compiled_boundary())

    def test_lease_acquisition_uses_its_borrowed_cursor_without_record_initialization(self):
        conn = MagicMock()
        cur = conn.cursor.return_value.__enter__.return_value
        offline_orm.prepare(cur)
        cur.fetchone.side_effect = [
            {"status": "running", "account_id": 7, "resource_family": "registration_completion",
             "data": {"registration_completion": True, "steps": ["password"]}},
            account_row(), {"lease_token": "fixture-lease"},
        ]
        with common.settlement_scope(self.domain), patch.object(
            common, "_connect", return_value=nullcontext(conn),
        ) as connect, patch.object(records, "_READY_KEY", "another-domain"), patch.object(
            records, "init", side_effect=AssertionError("captured read attempted record migration"),
        ) as initialize:
            token = runtime.acquire_account_lease(7, 33)
        self.assertEqual("fixture-lease", token)
        initialize.assert_not_called()
        self.assertEqual(1, connect.call_count)
        self.assertEqual(1, conn.cursor.call_count)
        queries = [str(call.args[0]) for call in cur.execute.call_args_list]
        self.assertTrue(any('"test_captured_business"."registered_accounts"' in query for query in queries))
        self.assertFalse(any(query.lstrip().upper().startswith(("CREATE", "ALTER")) for query in queries))

    def test_registration_reconcile_never_initializes_or_borrows_another_connection(self):
        cur = MagicMock()
        offline_orm.prepare(cur)
        cur.fetchone.side_effect = [
            parent_row(), {"id": 10, "status": "success", "data": {}}, {"id": 22}, {"last_run_id": 22},
            {"id": 33, "run_id": 34, "task_type": "password_setup", "status": "success",
             "completed_at": None, "error_message": None},
            account_row(), *terminal_diagnostic_rows(),
        ]
        with common.settlement_scope(self.domain), patch.object(records, "_READY_KEY", "another-domain"), patch.object(
            records, "init", side_effect=AssertionError("captured read attempted record migration"),
        ) as initialize, patch.object(common, "_connect") as connect, patch.object(postgres, "connect") as borrow:
            result = probes.reconcile_registration(cur, 22)
        self.assertEqual({"parent_task_id": 11, "status": "success"}, result)
        initialize.assert_not_called()
        connect.assert_not_called()
        borrow.assert_not_called()
        queries = [str(call.args[0]) for call in cur.execute.call_args_list]
        for name in ("registration_jobs", "registered_accounts"):
            self.assertTrue(any(f'"test_captured_business"."{name}"' in query for query in queries))

    def test_registration_job_closeout_reads_and_writes_through_captured_cursor(self):
        cur = MagicMock()
        offline_orm.prepare(cur)
        cur.rowcount = 1
        cur.fetchone.side_effect = [
            {
                "id": 10, "status": "partial_success", "account_id": 7,
                "data": {"config_snapshot": {
                    "password_enabled": True, "plan_check_enabled": True,
                    "twofa_enabled": True, "codex_enabled": True,
                }},
            },
            account_row(),
        ]
        with common.settlement_scope(self.domain), patch.object(
            records, "_READY_KEY", "another-domain",
        ), patch.object(
            records, "init", side_effect=AssertionError("captured read attempted record migration"),
        ) as initialize, patch.object(common, "_connect") as connect, patch.object(
            postgres, "connect", side_effect=AssertionError("captured read borrowed another connection"),
        ) as borrow:
            result = probes.reconcile_registration_job(
                cur, 10, account_id=7,
            )
        self.assertTrue(result)
        initialize.assert_not_called()
        connect.assert_not_called()
        borrow.assert_not_called()
        queries = [str(call.args[0]) for call in cur.execute.call_args_list]
        self.assertTrue(any('"test_captured_business"."registration_jobs"' in query for query in queries))
        self.assertTrue(any('"test_captured_business"."registered_accounts"' in query for query in queries))
        self.assertTrue(any(
            query.lstrip().upper().startswith("UPDATE")
            and '"test_captured_business"."registration_jobs"' in query
            for query in queries
        ))

    def test_ordinary_registration_reconcile_keeps_the_record_owner_read_path(self):
        cur = MagicMock()
        offline_orm.prepare(cur)
        cur.fetchone.side_effect = [
            parent_row(), {"id": 22}, {"last_run_id": 22},
            {"id": 33, "run_id": 34, "task_type": "password_setup", "status": "success",
             "completed_at": None, "error_message": None},
            *terminal_diagnostic_rows(),
        ]
        with patch.object(records, "get_row", side_effect=[
            {"id": 10, "status": "success"}, probes.merged_account_fixture(account_row()),
        ]) as read:
            result = probes.reconcile_registration(cur, 22)
        self.assertEqual("success", result["status"])
        self.assertEqual([records.JOBS, records.ACCOUNTS], [call.args[0] for call in read.call_args_list])
        self.assertTrue(all(call.kwargs["conn"] is cur.connection for call in read.call_args_list))


class CapturedRecordReadPostgresTests(PostgresTestCase):
    def setUp(self):
        self.enterContext(patch.object(legacy_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(legacy_task_store, "_READY_KEY", ""))
        store.reset_ready()
        store.init()

    def test_locked_account_and_registration_reconcile_survive_ready_cache_and_ambient_drift(self):
        account_id = record_fixtures.create_account({
            **account_row(), "email": f"captured-{uuid.uuid4().hex}@example.test",
        })
        job_id = record_fixtures.create_registration_job({"job_type": "registration_resume", "status": "success"})
        child = store.create_runtime_task(
            task_type="password_setup", account_id=account_id, email="captured@example.test",
            trigger="test", source_system="webui_runtime", resource_family="registration_completion",
            data={"registration_completion": True, "steps": ["password"]},
        )
        parent_id = fixture.create_waiting_registration_parent(account_id, job_id, child)
        domain = fixture.captured_settlement_domain(self.schema)
        with patch.dict(os.environ, {"TURB_DB_SCHEMA": "test_unrelated_domain",
                                    "OPERATION_TASK_DB_SCHEMA": "test_unrelated_domain"}), \
             patch.object(records, "_READY_KEY", "another-domain"), \
             patch.object(records, "init", side_effect=AssertionError("captured read attempted record migration")), \
             fixture.trace_captured_queries() as queries, common.settlement_scope(domain):
            token = runtime.acquire_account_lease(account_id, child["run"]["id"])
            self.assertTrue(token)
            result, parent_status, leases = fixture.finish_captured_run(account_id, child, parent_id, token, domain)
            self.assertEqual("success", result["status"])
            self.assertEqual("success", parent_status)
            self.assertEqual(0, leases)
        self.assertFalse(any(query.lstrip().upper().startswith(("CREATE", "ALTER")) for query in queries))
        self.assertTrue(all("test_unrelated_domain" not in query for query in queries))
