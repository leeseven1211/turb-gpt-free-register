"""验证 Codex 结算后的标记和路由释放。"""
from contextlib import ExitStack
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from core.codex import operation_service as oauth, token_refresh_service as refresh
from core.operations.settlement_contracts import OperationSettlementConflict, OperationSettlementPending


class CodexSettlementCleanupTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch("core.storage.postgres.connect", side_effect=AssertionError("offline")))
        self.stack.enter_context(patch("requests.sessions.Session.request", side_effect=AssertionError("offline")))

    def marker_repository(self, row):
        from core.storage import postgres, records
        cursor = Mock()
        cursor.__enter__ = Mock(return_value=cursor)
        cursor.__exit__ = Mock(return_value=False)
        cursor.rowcount = 1
        write = Mock()
        state = dict(row)
        state.setdefault("filename", "synthetic.json")

        def execute(sql, params):
            if sql.startswith("UPDATE "):
                write(sql, params)
                if str(state["__record_version"]) == str(params[-1]):
                    state.update(json.loads(params[0]))
                    state["__record_version"] = str(int(state["__record_version"]) + 1)
                else:
                    cursor.rowcount = 0

        def fetchone():
            raw = {key: value for key, value in state.items()
                   if key in records.CODEX_CREDENTIALS.promoted or key in {"id", "__record_version"}}
            raw["data"] = {key: value for key, value in state.items()
                           if key not in records.CODEX_CREDENTIALS.promoted and key not in {"id", "__record_version"}}
            return raw

        cursor.execute.side_effect = execute
        cursor.fetchone.side_effect = fetchone
        connection = Mock()
        connection.__enter__ = Mock(return_value=connection)
        connection.__exit__ = Mock(return_value=False)
        connection.cursor.return_value = cursor
        self.stack.enter_context(patch.object(postgres, "connect", return_value=connection))
        self.stack.enter_context(patch.object(records, "init", side_effect=AssertionError("cleanup attempted DDL")))
        return write

    def test_marker_cleanup_clears_exact_original_generation_and_rechecks_by_xmin(self):
        payload = {"filename": "synthetic.json", "credential_id": 9, "run_id": 73,
                   "marker_version": "original", "expected_record_version": "104", "expected_mtime": "v1"}
        write = self.marker_repository({
            "id": 9, "__record_version": "104", "mtime": "v1", "oauth_refresh_error": "request_pending",
            "oauth_refresh_settlement_run_id": 73, "oauth_refresh_settlement_version": "original",
        })
        self.assertIs(True, refresh.apply_settlement_marker(payload))
        self.assertEqual("104", write.call_args.args[1][-1])
        self.assertIsNone(json.loads(write.call_args.args[1][0])["oauth_refresh_error"])

    def test_marker_cleanup_never_clears_newer_run_even_at_same_filename(self):
        payload = {"filename": "synthetic.json", "credential_id": 9, "run_id": 73,
                   "marker_version": "original", "expected_record_version": "104", "expected_mtime": "v1"}
        write = self.marker_repository({
            "id": 9, "__record_version": "105", "mtime": "v2", "oauth_refresh_error": "request_pending",
            "oauth_refresh_settlement_run_id": 74, "oauth_refresh_settlement_version": "newer",
        })
        self.assertEqual("superseded", refresh.apply_settlement_marker(payload)["state"])
        write.assert_not_called()

    def test_marker_cleanup_unrelated_version_change_keeps_original_pending(self):
        payload = {"filename": "synthetic.json", "credential_id": 9, "run_id": 73,
                   "marker_version": "original", "expected_record_version": "104", "expected_mtime": "v1"}
        write = self.marker_repository({
            "id": 9, "__record_version": "105", "mtime": "v1", "oauth_refresh_error": "request_pending",
            "oauth_refresh_settlement_run_id": 73, "oauth_refresh_settlement_version": "original",
        })
        with self.assertRaises(OperationSettlementConflict):
            refresh.apply_settlement_marker(payload)
        write.assert_not_called()

    def test_marker_cleanup_committed_ack_loss_readback_does_not_clear_again(self):
        payload = {"filename": "synthetic.json", "credential_id": 9, "run_id": 73,
                   "marker_version": "original", "expected_record_version": "104", "expected_mtime": "v1"}
        write = self.marker_repository({
            "id": 9, "__record_version": "105", "mtime": "v1", "oauth_refresh_error": None,
            "oauth_refresh_settlement_state": "cleared",
            "oauth_refresh_settlement_run_id": 73, "oauth_refresh_settlement_version": "original",
        })
        self.assertIs(True, refresh.apply_settlement_marker(payload))
        write.assert_not_called()

    def test_route_cleanup_does_not_repeat_physical_release_after_metadata_ack_loss(self):
        route = Mock()
        cleanup = oauth._RouteCleanup(route, 83, 11)
        with patch.object(oauth.operation_task_store, "release_resource", side_effect=[RuntimeError("synthetic ACK"), True]):
            with self.assertRaises(RuntimeError):
                cleanup.release()
            self.assertFalse(cleanup.released)
            self.assertTrue(cleanup.release())
        self.assertEqual(1, route.release.call_count)

    def test_route_cleanup_early_provider_released_flag_cannot_replace_persistent_confirmation(self):
        from core.storage import postgres, records
        route = Mock()
        route.lease = SimpleNamespace(lease_id="original-proxy", state="released",
                                      metadata={"persistent_lease": True})
        cleanup = oauth._RouteCleanup(route, 83, 11)
        cursor = Mock()
        cursor.__enter__ = Mock(return_value=cursor)
        cursor.__exit__ = Mock(return_value=False)
        cursor.fetchone.side_effect = [
            {"lease_id": "original-proxy", "state": "leased"},
            {"lease_id": "original-proxy", "state": "released"},
        ]
        connection = Mock(__enter__=Mock(), __exit__=Mock(return_value=False))
        connection.__enter__.return_value = connection
        connection.cursor.return_value = cursor
        with (
            patch.object(postgres, "connect", return_value=connection),
            patch.object(records, "init", side_effect=AssertionError("cleanup attempted DDL")),
            patch.object(oauth.operation_task_store, "release_resource", return_value=True) as mark,
        ):
            with self.assertRaises(OperationSettlementPending):
                cleanup.release()
            self.assertFalse(cleanup.released)
            mark.assert_not_called()
            self.assertTrue(cleanup.release())
            self.assertEqual(["original-proxy", "original-proxy"], [
                call.args[1][0] for call in cursor.execute.call_args_list
            ])
        self.assertEqual(1, route.release.call_count)

    def test_marker_cleanup_captured_domain_never_reinitializes_records_after_cache_drift(self):
        from core.storage import postgres, records
        from core.storage.operations.common import settlement_scope
        from core.operations.settlement_contracts import SettlementDomain

        payload = {"filename": "synthetic.json", "credential_id": 9, "run_id": 73,
                   "marker_version": "original", "expected_record_version": "104", "expected_mtime": "v1"}
        cursor = Mock()
        cursor.__enter__ = Mock(return_value=cursor)
        cursor.__exit__ = Mock(return_value=False)
        cursor.fetchone.return_value = {
            "id": 9, "filename": "synthetic.json", "__record_version": "104", "mtime": "v1",
            "data": {"oauth_refresh_error": "request_pending", "oauth_refresh_settlement_run_id": 73,
                     "oauth_refresh_settlement_version": "original"},
        }
        cursor.rowcount = 1
        connection = Mock()
        connection.__enter__ = Mock(return_value=connection)
        connection.__exit__ = Mock(return_value=False)
        connection.cursor.return_value = cursor
        domain = SettlementDomain("synthetic-offline", "operation_origin", "credential_origin", "synthetic-domain")
        with (
            patch.object(postgres, "connect", return_value=connection) as connect,
            patch.object(records, "_READY_KEY", "different-database-schema"),
            patch.object(records, "init", side_effect=AssertionError("cleanup attempted DDL")) as init,
            settlement_scope(domain, deadline=123.0),
        ):
            self.assertIs(True, refresh.apply_settlement_marker(payload, deadline=123.0))
        init.assert_not_called()
        connect.assert_called_once()
        self.assertEqual(123.0, connect.call_args.kwargs["deadline"])
        sql = [str(call.args[0]) for call in cursor.execute.call_args_list]
        self.assertTrue(any('"credential_origin"."codex_credentials"' in statement for statement in sql))
        self.assertFalse(any("CREATE" in statement.upper() for statement in sql))

    def test_marker_capture_uses_existing_table_after_cache_drift_and_keeps_secrets_out_of_payload(self):
        write = self.marker_repository({
            "id": 9, "__record_version": "104", "mtime": "v1",
            "oauth_refresh_error": "request_pending",
            "content": {"access_token": "synthetic-access", "refresh_token": "synthetic-refresh"},
        })
        with patch.object(refresh.operation_runtime_store, "fence_execution", return_value={}) as fence:
            payload = refresh._capture_settlement_marker(
                "synthetic.json", 73,
                {"access_token": "synthetic-access", "refresh_token": "synthetic-refresh"},
                execution_id="synthetic-execution", lease_token="synthetic-lease",
            )
        fence.assert_called_once()
        self.assertEqual("105", payload["expected_record_version"])
        self.assertEqual("104", write.call_args.args[1][-1])
        self.assertEqual(73, payload["run_id"])
        self.assertNotIn("synthetic-access", json.dumps(payload))
        self.assertNotIn("synthetic-refresh", json.dumps(payload))

    def test_route_cleanup_persistent_readback_never_initializes_records(self):
        from core.storage import postgres, records
        from core.operations.settlement_contracts import SettlementDomain

        route = Mock()
        route.lease = SimpleNamespace(lease_id="original-proxy", state="released",
                                      metadata={"persistent_lease": True})
        domain = SettlementDomain("synthetic-offline", "operation_origin", "credential_origin", "synthetic-domain")
        cleanup = oauth._RouteCleanup(route, 83, None, domain=domain)
        cursor = Mock()
        cursor.__enter__ = Mock(return_value=cursor)
        cursor.__exit__ = Mock(return_value=False)
        cursor.fetchone.return_value = {"lease_id": "original-proxy", "state": "released"}
        connection = Mock()
        connection.__enter__ = Mock(return_value=connection)
        connection.__exit__ = Mock(return_value=False)
        connection.cursor.return_value = cursor
        with (
            patch.object(postgres, "connect", return_value=connection) as connect,
            patch.object(records, "_READY_KEY", "different-database-schema"),
            patch.object(records, "init", side_effect=AssertionError("cleanup attempted DDL")) as init,
        ):
            self.assertTrue(cleanup.release(deadline=123.0))
        init.assert_not_called()
        self.assertEqual(123.0, connect.call_args.kwargs["deadline"])
        self.assertIn('"credential_origin"."proxy_leases"', cursor.execute.call_args.args[0])
        self.assertEqual(("original-proxy",), cursor.execute.call_args.args[1])


if __name__ == "__main__":
    unittest.main()
