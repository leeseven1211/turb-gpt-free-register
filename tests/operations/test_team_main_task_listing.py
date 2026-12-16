"""Team 主任务公开列表的分页、分面与历史入口回归。"""
from unittest.mock import patch

from core import account_task_store, operation_task_store
from core.operations import query_service
from core.operations.contracts import OperationQuery
from tests.storage_support import team_main_task_listing as fixture
from tests.support_pg import PostgresTestCase


class TeamMainTaskListingTests(PostgresTestCase):
    def setUp(self):
        self.schema_patch = patch.object(account_task_store, "_SCHEMA", self.schema)
        self.schema_patch.start()
        account_task_store.init()
        operation_task_store.reset_ready()
        operation_task_store.init()
        self.ids = fixture.create_scenario()

    def tearDown(self):
        self.schema_patch.stop()

    def _visible(self):
        return [self.ids[key] for key in (
            "unknown_team_root", "external_parent_child", "foreign_team_child", "deleted_parent_child", "orphan",
            "ordinary_child", "ordinary_root", "root",
        )]

    def test_unfiltered_pages_and_facets_count_only_visible_main_tasks(self):
        expected = self._visible()
        for include_facets in (False, True):
            actual = []
            for page in range(1, 6):
                response = query_service.list_operations(OperationQuery(
                    page=page, page_size=2, include_facets=include_facets, include_batches=False,
                ))
                self.assertEqual(len(expected), response["total"])
                actual.extend(row["id"] for row in response["items"])
                if include_facets:
                    values = {
                        name: {row["value"]: row["count"] for row in rows}
                        for name, rows in response["facets"].items()
                    }
                    self.assertEqual({"read-ordinary": 2, "team_member_remove": 6}, values["task_type"])
                    self.assertEqual({"success": 8}, values["status"])
                    self.assertEqual({"completed": 8}, values["target_status"])
                    self.assertEqual({"complete": 8}, values["stage"])
                    self.assertEqual({"1": 8}, values["run_count"])
            self.assertEqual(expected, actual)

    def test_filtered_pages_and_facets_use_the_same_main_task_scope(self):
        expected = [self.ids[key] for key in (
            "unknown_team_root", "external_parent_child", "foreign_team_child", "deleted_parent_child", "orphan", "root",
        )]
        actual = []
        for page in range(1, 5):
            response = query_service.list_operations(OperationQuery(
                source="team_management", task_type="team_member_remove", status="success",
                page=page, page_size=2, include_batches=False,
            ))
            self.assertEqual(6, response["total"])
            actual.extend(row["id"] for row in response["items"])
            self.assertEqual([{"value": "success", "count": 6}], response["facets"]["status"])
        self.assertEqual(expected, actual)

    def test_running_fast_path_keeps_team_child_out_of_public_results(self):
        response = operation_task_store.list_tasks(
            status="running", include_facets=False, public_status=True,
        )
        self.assertEqual(0, response["total"])
        self.assertEqual([], response["items"])

    def test_internal_reads_and_direct_child_details_retain_child_tasks(self):
        internal = operation_task_store.list_tasks(include_facets=False, public_status=False)
        self.assertEqual(11, internal["total"])
        internal_ids = {row["id"] for row in internal["items"]}
        self.assertTrue({self.ids["child"], self.ids["grandchild"], self.ids["known_team_child"]} <= internal_ids)
        detail = query_service.get_operation(self.ids["child"], include_events=False)
        self.assertEqual(self.ids["root"], detail["parent_task_id"])
        self.assertEqual(self.ids["child"], detail["id"])

    def test_task_id_search_keeps_main_task_scope_without_changing_detail_lookup(self):
        response = query_service.list_operations(OperationQuery(
            task_id=f"#{self.ids['child']}", include_batches=False,
        ))
        self.assertEqual(0, response["total"])
        self.assertEqual([], response["items"])
        direct = query_service.get_operation(self.ids["child"], include_events=False)
        self.assertEqual(self.ids["child"], direct["id"])

    def test_target_filter_finds_nested_children_and_pending_fixed_member_targets(self):
        ids = fixture.create_search_scenario()
        for needle, key in (
            ("nested-member@example.test", "root"), ("777", "root"),
            ("pending-member@example.test", "pending_root"), ("999", "pending_root"),
            ("199", "pending_root"),
            ("legacy-member@example.test", "legacy_root"),
        ):
            with self.subTest(needle=needle):
                response = query_service.list_operations(OperationQuery(
                    target=needle, include_batches=False,
                ))
                self.assertEqual(1, response["total"])
                self.assertEqual([ids[key]], [row["id"] for row in response["items"]])
                self.assertEqual([{"value": "success", "count": 1}], response["facets"]["status"])

    def test_text_search_keeps_main_results_and_does_not_cross_team_or_source(self):
        ids = fixture.create_search_scenario()
        for needle, keys in (
            ("nested-member@example.test", ["root"]), ("pending-member@example.test", ["pending_root"]),
            ("foreign-team@example.test", ["foreign_team_child"]),
            ("ordinary-member@example.test", ["ordinary_child"]), ("hidden-target@example.test", []),
        ):
            with self.subTest(needle=needle):
                response = query_service.list_operations(OperationQuery(q=needle, include_batches=False))
                self.assertEqual(len(keys), response["total"])
                self.assertEqual([ids[key] for key in keys], [row["id"] for row in response["items"]])
