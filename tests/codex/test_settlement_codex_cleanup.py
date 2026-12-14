"""验证 Codex 结算后的标记和路由释放。"""
from contextlib import ExitStack
import json
import re
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from core.codex import operation_service as oauth, token_refresh_service as refresh
from core.operations.settlement_contracts import OperationSettlementConflict, OperationSettlementPending
from tests.storage_support.codex_marker_repository import marker_repository
from tests.storage_support.codex_cleanup_observation import cleanup_snapshot


class CodexSettlementCleanupTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch("core.storage.postgres.connect", side_effect=AssertionError("offline")))
        self.stack.enter_context(patch("requests.sessions.Session.request", side_effect=AssertionError("offline")))

    def marker_repository(self, row):
        return marker_repository(self.stack, row)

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
        route = Mock()
        route.lease = SimpleNamespace(lease_id="original-proxy", state="released",
                                      metadata={"persistent_lease": True})
        cleanup = oauth._RouteCleanup(route, 83, 11)
        with (
            cleanup_snapshot([
                {"lease_id": "original-proxy", "state": "leased"},
                {"lease_id": "original-proxy", "state": "released"},
            ]) as observed,
            patch.object(oauth.operation_task_store, "release_resource", return_value=True) as mark,
        ):
            with self.assertRaises(OperationSettlementPending):
                cleanup.release()
            self.assertFalse(cleanup.released)
            mark.assert_not_called()
            self.assertTrue(cleanup.release())
            self.assertEqual(["original-proxy", "original-proxy"], [
                call[1][0] for call in observed.executions
            ])
        self.assertEqual(1, route.release.call_count)

    def test_marker_cleanup_captured_domain_never_reinitializes_records_after_cache_drift(self):
        from core.operations.settlement_contracts import SettlementDomain

        payload = {"filename": "synthetic.json", "credential_id": 9, "run_id": 73,
                   "marker_version": "original", "expected_record_version": "104", "expected_mtime": "v1"}
        row = {
            "id": 9, "filename": "synthetic.json", "__record_version": "104", "mtime": "v1",
            "data": {"oauth_refresh_error": "request_pending", "oauth_refresh_settlement_run_id": 73,
                     "oauth_refresh_settlement_version": "original"},
        }
        domain = SettlementDomain("synthetic-offline", "operation_origin", "credential_origin", "synthetic-domain")
        with cleanup_snapshot(row, drift=True, domain=domain) as observed:
            self.assertIs(True, refresh.apply_settlement_marker(payload, deadline=123.0))
        self.assertEqual(0, observed.initialization_calls)
        self.assertEqual(1, observed.connect_calls)
        self.assertEqual(123.0, observed.deadline)
        sql = [str(call[0]) for call in observed.executions]
        self.assertTrue(any('"credential_origin"."codex_credentials"' in statement for statement in sql))
        self.assertFalse(any(re.search(r'\bCREATE\b', statement, re.IGNORECASE) for statement in sql))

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
        from core.operations.settlement_contracts import SettlementDomain

        route = Mock()
        route.lease = SimpleNamespace(lease_id="original-proxy", state="released",
                                      metadata={"persistent_lease": True})
        domain = SettlementDomain("synthetic-offline", "operation_origin", "credential_origin", "synthetic-domain")
        cleanup = oauth._RouteCleanup(route, 83, None, domain=domain)
        row = {"lease_id": "original-proxy", "state": "released"}
        with cleanup_snapshot(row, drift=True) as observed:
            self.assertTrue(cleanup.release(deadline=123.0))
        self.assertEqual(0, observed.initialization_calls)
        self.assertEqual(123.0, observed.deadline)
        self.assertIn('"credential_origin"."proxy_leases"', observed.executions[-1][0])
        self.assertEqual(("original-proxy",), observed.executions[-1][1])


if __name__ == "__main__":
    unittest.main()
