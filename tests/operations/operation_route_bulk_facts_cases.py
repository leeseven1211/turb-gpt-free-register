"""操作路由批量写入的真实事实与语句计数回归。"""
from __future__ import annotations
from core.storage.operations.bulk_selection_freeze import freeze_account_selection
import logging
import uuid
from unittest.mock import patch
from flask import Flask
from core.bulk_operations import catalog
from core.operations import task_gateway
from core.storage.operations import store as operation
from core.storage.operations import bulk, legacy_task_store
from tests.support_pg import PostgresTestCase
from tests.storage_support import operations_route_facts as route_facts
from tests.storage_support import record_fixtures
from webui import runtime
from webui.routes import operations


class BulkOperationFactTests(PostgresTestCase):
    def setUp(self):
        self.enterContext(patch.object(legacy_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(legacy_task_store, "_READY_KEY", ""))
        legacy_task_store.init()
        app = Flask("operation-bulk-facts")
        app.register_blueprint(operations.create_operations_blueprint(
            runtime.WebUIContext(app, logging.getLogger(__name__)),
        ))
        self.client = app.test_client()
        operation.init()

    def _task(self, *, status="failed", data=None):
        return route_facts.create_route_task(status=status, data=data)

    def test_delete_hides_terminal_selection_in_one_update_and_preserves_runs(self):
        terminal_a, terminal_b = self._task(), self._task()
        active = self._task(status="queued")
        route_facts.install_delete_counter()

        response = self.client.post("/api/operations/bulk", json={
            "action": "delete", "task_ids": [terminal_b, active, terminal_a, 99999, terminal_b],
        })
        self.assertEqual(200, response.status_code)
        payload = response.get_json()
        self.assertEqual([terminal_b, terminal_a], payload["deleted"])
        self.assertEqual([active, 99999], [row["task_id"] for row in payload["skipped"]])
        self.assertEqual(route_facts.delete_counter_and_runs(), (1, 3))

    def test_default_cancel_updates_only_selected_queued_runs_in_one_statement(self):
        selected = [self._task(status="queued"), self._task(status="queued")]
        running, omitted = self._task(status="running"), self._task(status="queued")
        route_facts.install_cancel_counter()
        with (
            patch.object(task_gateway, "operation_action", return_value=task_gateway.default_operation_cancel),
            patch.object(task_gateway, "notify_dispatch") as notify,
        ):
            response = self.client.post("/api/operations/bulk", json={
                "action": "cancel", "task_ids": [selected[0], running, selected[1]],
            })
            notify.assert_called_once()

        self.assertEqual(200, response.status_code)
        self.assertEqual(selected, [item["task_id"] for item in response.json["accepted"]])
        self.assertEqual([running], [item["task_id"] for item in response.json["skipped"]])
        count, run_states, event_tasks = route_facts.cancel_counter_and_states()
        self.assertEqual(count, 1)
        self.assertEqual(dict(zip([*selected, running, omitted], ["cancelled", "cancelled", "running", "queued"])), run_states)
        self.assertEqual(set(selected), event_tasks)

    def test_managed_retry_creates_one_round_per_original_batch(self):
        bulk.init()
        accounts = record_fixtures.seed_accounts( [
            {"email": f"managed-retry-{i}@example.test", "created_at": "2026-11-24T12:00:00",
             "updated_at": "2026-11-24T12:00:00"}
            for i in range(3)
        ])

        def make_batch(ids):
            with patch.object(catalog, "capture_settings", return_value={
                "config_revision": "test", "effective_settings": {},
            }):
                selection = bulk.create_selection(
                    request_key=uuid.uuid4().hex, source={"kind": "ids", "ids": ids},
                    operation_key="plan_check", parameters={}, config_revision="test",
                )
                selection = freeze_account_selection(selection["id"])
                batch = bulk.create_batch(
                    request_key=uuid.uuid4().hex, selection_id=selection["id"], selection_revision=1,
                    operation_key="plan_check", parameters={}, config_revision="test", max_concurrency=3,
                )
            bulk.materialize_targets(batch["id"])
            targets = route_facts.batch_round_targets(batch["id"])
            return batch, targets

        first, first_targets = make_batch(accounts[:2])
        second, second_targets = make_batch(accounts[2:])
        tasks = [
            self._task(data={"bulk_target_round_id": target["id"]})
            for target in first_targets + second_targets
        ]
        body = {"action": "retry", "task_ids": tasks}
        headers = {"Idempotency-Key": "managed-selection-retry"}
        response = self.client.post("/api/operations/bulk", json=body, headers=headers)
        replay = self.client.post("/api/operations/bulk", json={
            "action": "retry", "task_ids": list(reversed(tasks)),
        }, headers=headers)
        self.assertEqual(200, response.status_code)
        self.assertEqual(3, response.get_json()["accepted_count"])
        self.assertEqual(3, replay.get_json()["accepted_count"])
        self.assertEqual([
            {"batch_id": batch["id"], "query_spec": {"source": {"view": "current"}, "selection": {
                "kind": "targets", "target_ids": [str(target["canonical_target_id"]) for target in targets],
            }}}
            for batch, targets in ((first, first_targets), (second, second_targets))
], route_facts.manual_retry_round_selections())
