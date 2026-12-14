"""Team 操作的独立主题回归。"""
from __future__ import annotations
from unittest.mock import patch
from core import account_task_store, operation_task_store
from core.operations import query_service, task_gateway
from core.operations.contracts import OperationQuery
from tests.support_pg import PostgresTestCase
from tests.storage_support import operations_team_seams as fixture


class TeamOperationStorageTests(PostgresTestCase):
    def setUp(self):
        self.schema_patch = patch.object(account_task_store, "_SCHEMA", self.schema)
        self.schema_patch.start()
        self.addCleanup(self.schema_patch.stop)
        account_task_store.init()
        operation_task_store.reset_ready()
        operation_task_store.init()

    def _task(self, source, *, team_id=None, status="success", parent_id=None, task_type="team_sync", text=""):
        return fixture.create_team_query_task(source, team_id=team_id, status=status, parent_id=parent_id, task_type=task_type, text=text)

    def test_team_filter_scopes_parents_children_total_facets_and_pages_exactly(self):
        parent = self._task("team-parent", team_id=12, status="success")
        child = self._task("team-child", team_id=12, status="failed", parent_id=parent, task_type="team_join")
        self._task("team-other", team_id=112, task_type="other-team", text="Team12@example.test")
        self._task("team-json-only", task_type="json-only", text="12")
        query = dict(team_id=12, include_batches=False, page_size=1)
        first = query_service.list_operations(OperationQuery(**query))
        second = query_service.list_operations(OperationQuery(page=2, **query))
        beyond = query_service.list_operations(OperationQuery(page=3, **query))
        self.assertEqual([2, 2, 2], [row["total"] for row in (first, second, beyond)])
        self.assertEqual([child, parent], [first["items"][0]["id"], second["items"][0]["id"]])
        self.assertEqual([], beyond["items"])
        self.assertEqual(
            [("team_join", 1), ("team_sync", 1)],
            [(item["value"], item["count"]) for item in first["facets"]["task_type"]],
        )
        self.assertEqual(
            [("failed", 1), ("success", 1)],
            [(item["value"], item["count"]) for item in first["facets"]["status"]],
        )
        combined = query_service.list_operations(OperationQuery(
            team_id=12, status="failed", include_batches=False,
        ))
        self.assertEqual(1, combined["total"])
        self.assertEqual([child], [item["id"] for item in combined["items"]])
        self.assertEqual(first["facets"]["status"], combined["facets"]["status"])
        empty = query_service.list_operations(OperationQuery(team_id=2, include_batches=False))
        self.assertEqual((0, []), (empty["total"], empty["items"]))
        self.assertTrue(all(not values for values in empty["facets"].values()))
        running = query_service.list_operations(OperationQuery(
            team_id=12, status="running", include_facets=False, include_batches=False,
        ))
        self.assertEqual((0, []), (running["total"], running["items"]))

    def test_gateway_persists_team_id_for_parent_and_child_tasks(self):
        parent = task_gateway.submit_durable_operation(
            task_type="team_sync", account_id=None, email="", team_id=12,
            source_id="team-submit-parent", dispatch=False,
        )
        child = task_gateway.submit_durable_operation(
            task_type="team_join", account_id=None, email="", team_id=12,
            source_id="team-submit-child", parent_task_id=parent["task_id"], dispatch=False,
        )
        found = operation_task_store.list_tasks(team_id=12, include_facets=False)
        self.assertEqual(2, found["total"])
        self.assertEqual({parent["task_id"], child["task_id"]}, {row["id"] for row in found["items"]})
        self.assertEqual([12, 12], fixture.persisted_team_ids())

    def test_team_batch_and_tasks_use_the_callers_transaction(self):
        with fixture.team_submission_scope() as work:
            with self.assertRaisesRegex(RuntimeError, "回滚受理"):
                with work.submission_attempt():
                    batch = work.create_team_batch()
                    work.queue_team_task(batch)
                    raise RuntimeError("回滚受理")
            self.assertEqual((0, 0), work.batch_and_task_counts())

    def test_team_batch_navigation_only_contains_batches_with_matching_visible_tasks(self):
        team_batch = operation_task_store.create_runtime_batch(
            batch_type="team_sync", title="目标 Team", requested_count=1,
        )
        other_batch = operation_task_store.create_runtime_batch(
            batch_type="team_sync", title="其他 Team", requested_count=1,
        )
        for team_id, batch in ((12, team_batch), (112, other_batch)):
            task_gateway.submit_durable_operation(
                task_type="team_sync", account_id=None, email="", team_id=team_id,
                batch_id=batch["id"], source_id=f"team-batch-{team_id}", dispatch=False,
            )
        result = query_service.list_operations(OperationQuery(team_id=12))
        self.assertEqual([team_batch["id"]], [batch["id"] for batch in result["batches"]])
        self.assertEqual(1, result["total"])

    def test_reused_task_keeps_original_batch_and_matches_each_exact_batch_reference(self):
        old_batch, new_batch, other_batch = [
            operation_task_store.create_runtime_batch(
                batch_type="team_sync", title=title, requested_count=1,
            )
            for title in ("原同步批次", "复用同步批次", "其他团队批次")
        ]
        reused = task_gateway.submit_durable_operation(
            task_type="team_sync", account_id=None, email="", team_id=12,
            batch_id=old_batch["id"], source_id="team-multi-batch-reused", dispatch=False,
        )
        other = task_gateway.submit_durable_operation(
            task_type="team_sync", account_id=None, email="", team_id=112,
            batch_id=other_batch["id"], source_id="team-multi-batch-other", dispatch=False,
        )
        fixture.link_reused_batch_items(new_batch, reused, other)
        reused_query = query_service.list_operations(OperationQuery(
            team_id=12, batch_id=new_batch["id"], include_batches=False,
        ))
        self.assertEqual(1, reused_query["total"])
        self.assertEqual([reused["task_id"]], [item["id"] for item in reused_query["items"]])
        self.assertEqual(old_batch["id"], reused_query["items"][0]["batch_id"])
        navigation = query_service.list_operations(OperationQuery(team_id=12))
        self.assertEqual(
            [new_batch["id"], old_batch["id"]], [batch["id"] for batch in navigation["batches"]],
        )
        local = task_gateway.submit_durable_operation(
            task_type="team_reverify", account_id=None, email="", team_id=12,
            batch_id=new_batch["id"], source_id="team-multi-batch-local", dispatch=False,
        )
        fixture.set_team_task_success(local)
        filtered = query_service.list_operations(OperationQuery(
            team_id=12, batch_id=new_batch["id"], status="success",
            page_size=1, include_batches=False,
        ))
        self.assertEqual(1, filtered["total"])
        self.assertEqual([local["task_id"]], [item["id"] for item in filtered["items"]])
        self.assertEqual(
            [("queued", 1), ("success", 1)],
            [(item["value"], item["count"]) for item in filtered["facets"]["status"]],
        )
        old = query_service.list_operations(OperationQuery(
            team_id=12, batch_id=old_batch["id"], include_batches=False,
        ))
        self.assertEqual([reused["task_id"]], [item["id"] for item in old["items"]])
        beyond = query_service.list_operations(OperationQuery(
            team_id=12, batch_id=new_batch["id"], page=3, page_size=1, include_batches=False,
        ))
        self.assertEqual((2, []), (beyond["total"], beyond["items"]))
        self.assertEqual(
            [("team_reverify", 1), ("team_sync", 1)],
            [(item["value"], item["count"]) for item in beyond["facets"]["task_type"]],
        )

    def test_team_coordinators_keep_control_after_child_creation_and_completion(self):

        for task_type in ("team_join", "team_join_request", "team_probe", "team_sync", "team_reverify"):
            with self.subTest(task_type=task_type):
                parent = task_gateway.submit_durable_operation(
                    task_type=task_type, account_id=None, email="", team_id=12,
                    source_system="team_management", source_id=f"{task_type}-parent", dispatch=False,
                )
                child = task_gateway.submit_durable_operation(
                    task_type="team_invite", account_id=None, email="", team_id=12,
                    source_system="team_management", source_id=f"{task_type}-child",
                    parent_task_id=parent["task_id"], dispatch=False,
                )
                self.assertEqual(("queued", "queued"), fixture.reconcile_successful_team_child(parent, child))
