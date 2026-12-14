"""Team 操作的独立主题回归。"""
from __future__ import annotations
import unittest
from unittest.mock import patch
from core.operations import action_service, task_gateway


from tests.operations.team_operation_client import _client


class TeamRetryRequestTests(unittest.TestCase):
    def setUp(self):
        self.client = _client()
        self.task = {
            "id": 41, "task_type": "team_join", "source_system": "native_operations",
            "team_id": 12, "status": "failed", "target_status": "unknown", "runs": [],
        }
        self.read = patch.object(action_service.operation_task_store, "get_task", return_value=self.task)
        self.read.start()
        self.managed = patch("core.bulk_operations.service.retry_managed_task", return_value=None)
        self.managed.start()
        self.addCleanup(self.read.stop)
        self.addCleanup(self.managed.stop)

    def _retry(self, handler, *, headers=None, body=None):
        with patch.object(task_gateway, "operation_action", return_value=handler):
            return self.client.post("/api/operations/41/retry", headers=headers or {}, json=body)

    def test_http_key_reaches_new_handler_and_replayed_active_task(self):
        calls = []
        receipts = {}

        def retry(task, *, request_key=None):
            calls.append(request_key)
            if request_key not in receipts:
                receipts[request_key] = {"accepted": True, "task_id": task["id"], "run_id": 51}
                task["status"] = "running"
            return receipts[request_key]

        key = "team-retry-request-001"
        first = self._retry(retry, headers={"Idempotency-Key": key})
        second = self._retry(retry, headers={"Idempotency-Key": key})
        self.assertEqual((202, 202), (first.status_code, second.status_code))
        self.assertEqual(first.get_json(), second.get_json())
        self.assertEqual([key, key], calls)
        self.assertEqual(1, len(receipts))

    def test_unbound_team_probe_replays_through_coordinator_while_active(self):
        self.task.pop("team_id")
        self.task.update(task_type="team_probe", source_system="team_management", status="running")
        seen = []

        def retry(_task, *, request_key=None):
            seen.append(request_key)
            return {"accepted": True, "reused": True, "task_id": "41", "run_id": "51"}

        response = self._retry(retry, headers={"Idempotency-Key": "team-probe-retry-request-001"})
        self.assertEqual(202, response.status_code)
        self.assertTrue(response.get_json()["reused"])
        self.assertEqual(["team-probe-retry-request-001"], seen)

    def test_body_key_is_forwarded_and_mismatched_keys_are_rejected(self):
        seen = []

        def retry(_task, *, request_key=None):
            seen.append(request_key)
            return {"accepted": True, "run_id": 51}

        response = self._retry(retry, body={"idempotency_key": "team-body-request-001"})
        self.assertEqual(202, response.status_code)
        self.assertEqual(["team-body-request-001"], seen)
        conflict = self._retry(
            retry, headers={"Idempotency-Key": "team-header-request-001"},
            body={"idempotency_key": "team-body-request-001"},
        )
        self.assertEqual(422, conflict.status_code)
        self.assertEqual("idempotency_key_mismatch", conflict.get_json()["error_code"])
        self.assertEqual(1, len(seen))

    def test_old_single_argument_handler_keeps_its_call_contract(self):
        self.task.pop("team_id")
        observed = []

        def retry(task):
            observed.append(task["id"])
            return {"accepted": True, "run_id": 51}

        response = self._retry(retry, headers={"Idempotency-Key": "legacy-retry-request-001"})
        self.assertEqual(202, response.status_code)
        self.assertEqual([41], observed)

    def test_handler_type_error_is_not_retried_as_legacy_signature(self):
        attempts = []

        def retry(_task, *, request_key=None):
            attempts.append(request_key)
            raise TypeError("团队处理器内部类型错误")

        response = self._retry(retry, headers={"Idempotency-Key": "team-error-request-001"})
        self.assertEqual(503, response.status_code)
        self.assertIn("团队处理器内部类型错误", response.get_json()["error"])
        self.assertEqual(["team-error-request-001"], attempts)

    def test_team_retry_requires_valid_key_and_preserves_classified_domain_status(self):
        from core.teams.errors import TeamError

        attempts = []

        def retry(_task, *, request_key=None):
            attempts.append(request_key)
            raise TeamError("idempotency_conflict", "请求键已用于其他目标。", status=409,
                            details={"team_id": "12"})

        for headers in ({}, {"Idempotency-Key": "short"}, {"Idempotency-Key": "x" * 129}):
            with self.subTest(headers_present=bool(headers)):
                response = self._retry(retry, headers=headers)
                self.assertEqual(422, response.status_code)
                self.assertIn(response.get_json()["error_code"], {
                    "idempotency_key_required", "idempotency_key_invalid",
                })
        self.assertEqual([], attempts)
        response = self._retry(retry, headers={"Idempotency-Key": " team-conflict-request-001 "})
        self.assertEqual(409, response.status_code)
        self.assertEqual("idempotency_conflict", response.get_json()["error_code"])
        self.assertEqual({"team_id": "12"}, response.get_json()["details"])
        self.assertEqual(["team-conflict-request-001"], attempts)
