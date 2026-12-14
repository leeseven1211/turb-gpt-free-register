"""贩卖区与活跃账号共用查询范围的隔离回归。"""
from __future__ import annotations

from core.storage.accounts import query as query_compiler

from core import db
from core.accounts import query
from core.sales import store as sales
from core.storage import admin_repository as admin, postgres
from core.storage.accounts import cleanup
from tests.support_pg import PostgresTestCase
from webui.app import create_app
from tests.storage_support import record_fixtures
from tests.storage_support import account_record_access
from tests.storage_support import account_sales_visibility_observations1


ACTIVE_SCOPE = {"archived": "0", "plus_scope": "non_plus", "team_scope": "non_team"}


class AccountSalesVisibilityTests(PostgresTestCase):
    def setUp(self):
        account_record_access.initialize_record_schema()
        sales.reset_ready()
        sales.init()

    def _assert_active_ids(self, expected):
        request = admin.PageRequest(page_size=100)
        listed = admin.list_accounts(request, **ACTIVE_SCOPE)
        statuses = admin.list_account_statuses(request, compact=True, **ACTIVE_SCOPE)
        for result in (listed, statuses):
            self.assertEqual(expected, [row["id"] for row in result["items"]])
            self.assertEqual(len(expected), result["total"])
        self.assertEqual(len(expected), admin.account_query_count(ACTIVE_SCOPE))
        for facets in (listed["facets"], admin.account_query_facets(ACTIVE_SCOPE)):
            self.assertEqual(len(expected), sum(row["count"] for row in facets.get("source", [])))
        for where, params in (query_compiler.compile_query(ACTIVE_SCOPE),
                              cleanup.scope_predicate("0", "non_plus", "non_team")):
            with postgres.connect() as conn, conn.cursor() as cur:
                cur.execute(f"SELECT a.id FROM {postgres.qualified('registered_accounts')} a "
                            f"WHERE {where} ORDER BY a.id DESC", params)
                self.assertEqual(expected, [row[0] for row in cur.fetchall()])
        return listed

    def test_all_unreleased_local_sales_states_leave_active_scope(self):
        ids = record_fixtures.seed_accounts([
            {"email": f"sales-scope-{index}@example.test", "email_source": "outlook"}
            for index in range(6)
        ])
        for account_id, status, sync_status in (
            (ids[0], "for_sale", "idle"), (ids[1], "listed", "success"),
            (ids[2], "sold", "idle"), (ids[3], "for_sale", "failed"),
        ):
            item = sales.add_item(source_id="local", account_id=account_id, email="sales@example.test")
            sales.patch_item(item["id"], {"status": status, "sync_status": sync_status})
        # 相同数字 ID 的远端账号属于另一个来源，不能隐藏本机账号。
        sales.save_source({"id": "oracle", "name": "远端账号", "kind": "remote"})
        sales.add_item(source_id="oracle", account_id=ids[4], email="remote@example.test")
        self._assert_active_ids([ids[5], ids[4]])
        self.assertEqual(5, sales.list_items()["total"])
        for account_id in ids:
            self.assertFalse(db.get_account(account_id)["archived"])

    def test_releasing_sales_item_restores_active_visibility_without_archiving(self):
        account_id, = record_fixtures.seed_accounts([
            {"email": "sales-release@example.test", "email_source": "outlook"},
        ])
        before = self._assert_active_ids([account_id])
        item = sales.add_item(source_id="local", account_id=account_id, email="sales-release@example.test")
        hidden = self._assert_active_ids([])
        self.assertNotEqual(before["revision"], hidden["revision"])
        sales.release_item(item["id"], archived=False)
        self._assert_active_ids([account_id])
        self.assertEqual(0, sales.list_items()["total"])
        self.assertFalse(db.get_account(account_id)["archived"])

    def test_http_active_scope_excludes_sales_but_other_scopes_keep_source_accounts(self):
        active, plus, archived = record_fixtures.seed_accounts([
            {"email": "sales-active@example.test", "email_source": "outlook"},
            {"email": "sales-plus@example.test", "email_source": "outlook", "current_plan_type": "plus"},
            {"email": "sales-archived@example.test", "email_source": "outlook", "archived": True},
        ])
        for account_id in (active, plus, archived):
            sales.add_item(source_id="local", account_id=account_id, email="source@example.test")
        client = create_app(auth_code="sales-scope-test").test_client()
        for scope, expected in (
            (ACTIVE_SCOPE, []),
            ({"archived": "0", "plus_scope": "plus"}, [plus]),
            ({"archived": "only"}, [archived]),
            ({"archived": "all"}, [archived, plus, active]),
        ):
            for endpoint in ("/api/accounts", "/api/accounts/plan-check-status"):
                with self.subTest(scope=scope, endpoint=endpoint):
                    response = client.get(endpoint, query_string={"page": 1, **scope},
                                          headers={"X-Auth-Code": "sales-scope-test"})
                    self.assertEqual(200, response.status_code)
                    self.assertEqual(expected, [row["id"] for row in response.json["items"]])
                    self.assertEqual(len(expected), response.json["total"])

    def test_freeze_compiles_saved_query_and_excludes_sales_without_service_sql(self):
        import uuid
        from core.storage.operations import bulk

        active, listed, archived = record_fixtures.seed_accounts([
            {"email": "freeze-active@example.test", "access_token": "synthetic"},
            {"email": "freeze-listed@example.test", "access_token": "synthetic"},
            {"email": "freeze-archived@example.test", "archived": True},
        ])
        sales.add_item(source_id="local", account_id=listed, email="freeze-listed@example.test")
        selection = bulk.create_selection(
            request_key=uuid.uuid4().hex, source={"kind": "query", "query": {"archived": "all"}},
            query_spec=query.normalize_query({"archived": "0"}),
            operation_key="plan_check", config_revision="synthetic",
        )
        frozen = bulk.freeze_selection(selection["id"])
        self.assertEqual(1, frozen["target_count"])
        self.assertEqual([active], [row["target_id"] for row in bulk.get_selection(selection["id"])["targets"]])


class AccountSalesUninitializedTests(PostgresTestCase):
    def test_active_query_does_not_initialize_sales_tables(self):
        account_id, = record_fixtures.seed_accounts([
            {"email": "without-sales@example.test", "email_source": "outlook"},
        ])
        listed = admin.list_accounts(admin.PageRequest(), **ACTIVE_SCOPE)
        self.assertEqual([account_id], [row["id"] for row in listed["items"]])
        observed_1 = account_sales_visibility_observations1.active_query_does_not_initialize_sales_tables_observations_4()
        self.assertIsNone(observed_1)
