"""Team 操作的独立主题回归。"""
from __future__ import annotations
import threading
from unittest.mock import patch
from core import account_task_store, operation_task_store
from core.operations import action_service, task_gateway
from tests.support_pg import PostgresTestCase


from tests.operations.team_operation_client import _client


class TeamBulkRetryRequestTests(PostgresTestCase):
    def setUp(self):
        self.client = _client()
        self.task = {
            "id": 41, "task_type": "team_join", "source_system": "team_management",
            "team_id": 12, "status": "failed", "target_status": "unknown", "runs": [],
        }
        self.schema_patch = patch.object(account_task_store, "_SCHEMA", self.schema)
        self.schema_patch.start()
        self.addCleanup(self.schema_patch.stop)
        account_task_store.init()
        operation_task_store.reset_ready()
        operation_task_store.init()

    def test_bulk_team_retries_use_distinct_stable_keys_for_each_fixed_task(self):
        observed = []
        receipts = {}

        def retry(task, *, request_key=None):
            observed.append((task["id"], request_key))
            receipts.setdefault(request_key, {"accepted": True, "run_id": 100 + task["id"]})
            return receipts[request_key]

        tasks = {
            41: {**self.task, "id": 41},
            42: {**self.task, "id": 42, "status": "running"},
        }
        with (
            patch.object(action_service.operation_task_store, "get_action_tasks_many", return_value=tasks),
            patch.object(task_gateway, "operation_action", return_value=retry),
        ):
            for _ in range(2):
                response = self.client.post(
                    "/api/operations/bulk", json={"action": "retry", "task_ids": [41, 42]},
                    headers={"Idempotency-Key": "team-bulk-retry-request-001"},
                )
                self.assertEqual(200, response.status_code)
                self.assertEqual(2, response.get_json()["accepted_count"])
        self.assertEqual(2, len(observed))
        self.assertNotEqual(observed[0][1], observed[1][1])
        self.assertTrue(all(16 <= len(key) <= 128 for _, key in observed))
        self.assertEqual(2, len(receipts))

    def test_bulk_key_binds_fixed_tasks_and_replays_before_task_state_checks(self):
        calls = []

        def retry(task, *, request_key=None):
            calls.append(task["id"])
            return {"accepted": True, "run_id": 100 + task["id"]}

        with (
            patch.object(action_service.operation_task_store, "get_action_tasks_many", return_value={
                41: {**self.task, "id": 41}, 42: {**self.task, "id": 42},
            }) as read,
            patch.object(task_gateway, "operation_action", return_value=retry),
        ):
            headers = {"Idempotency-Key": "team-bulk-fixed-request-001"}
            first = self.client.post("/api/operations/bulk",
                                     json={"action": "retry", "task_ids": [41, 42]}, headers=headers)
            read.return_value = {}
            replay = self.client.post("/api/operations/bulk",
                                      json={"action": "retry", "task_ids": [41, 42]}, headers=headers)
            changed = self.client.post("/api/operations/bulk",
                                       json={"action": "retry", "task_ids": [41]}, headers=headers)
            changed_action = self.client.post("/api/operations/bulk",
                                              json={"action": "cancel", "task_ids": [41, 42]}, headers=headers)
        self.assertEqual(200, first.status_code)
        self.assertEqual(first.get_json(), replay.get_json())
        self.assertEqual([41, 42], calls)
        self.assertEqual(409, changed.status_code)
        self.assertEqual(409, changed_action.status_code)
        self.assertEqual("idempotency_conflict", changed.get_json()["error_code"])
        read.assert_called_once()

    def test_bulk_replay_resumes_only_items_without_committed_receipts(self):
        attempts = []
        interrupted = False

        def retry(task, *, request_key=None):
            nonlocal interrupted
            attempts.append(task["id"])
            if task["id"] == 42 and not interrupted:
                interrupted = True
                raise SystemExit("模拟 HTTP 处理进程中断")
            return {"accepted": True, "run_id": 100 + task["id"]}

        with (
            patch.object(action_service.operation_task_store, "get_action_tasks_many", return_value={
                41: {**self.task, "id": 41}, 42: {**self.task, "id": 42},
            }),
            patch.object(task_gateway, "operation_action", return_value=retry),
        ):
            headers = {"Idempotency-Key": "team-bulk-resume-request-001"}
            with self.assertRaises(SystemExit):
                self.client.post("/api/operations/bulk",
                                 json={"action": "retry", "task_ids": [41, 42]}, headers=headers)
            resumed = self.client.post("/api/operations/bulk",
                                       json={"action": "retry", "task_ids": [41, 42]}, headers=headers)
        self.assertEqual(200, resumed.status_code)
        self.assertEqual(2, resumed.get_json()["accepted_count"])
        self.assertEqual([41, 42, 42], attempts)

    def test_concurrent_bulk_request_preserves_one_item_executor(self):
        attempts = []
        entered = threading.Event()
        release = threading.Event()
        responses = []

        def retry(task, *, request_key=None):
            attempts.append(task["id"])
            entered.set()
            self.assertTrue(release.wait(10))
            return {"accepted": True, "run_id": 141}

        def submit():
            responses.append(_client().post(
                "/api/operations/bulk", json={"action": "retry", "task_ids": [41]},
                headers={"Idempotency-Key": "team-bulk-concurrent-001"},
            ))

        with (
            patch.object(action_service.operation_task_store, "get_action_tasks_many",
                         return_value={41: self.task}),
            patch.object(task_gateway, "operation_action", return_value=retry),
        ):
            first = threading.Thread(target=submit)
            first.start()
            self.assertTrue(entered.wait(10))
            second = threading.Thread(target=submit)
            second.start()
            second.join(5)
            release.set()
            first.join(10)
            second.join(10)
            self.assertFalse(first.is_alive())
            self.assertFalse(second.is_alive())
        self.assertEqual([41], attempts)
        self.assertEqual([200, 503], sorted(response.status_code for response in responses))
        busy = next(response for response in responses if response.status_code == 503)
        self.assertTrue(busy.get_json()["retryable"])
