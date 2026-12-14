"""Plus 列表、轮询和批量选择按账号已有套餐归属。"""
from __future__ import annotations

from core import db
from core.accounts import query
from core.storage import admin_repository as admin
from tests.support_pg import PostgresTestCase
from webui.app import create_app
from tests.storage_support import record_fixtures


class AccountPlusScopeTests(PostgresTestCase):
    def test_list_poll_and_bulk_facets_use_the_same_plus_scope(self):
        current, historical, downgraded, unknown, archived_free = record_fixtures.seed_accounts([
            {"email": "current@example.test", "current_plan_type": "plus"},
            {"email": "historical@example.test", "archived": True, "plan_type": "  ChatGPT_Plus "},
            {"email": "downgraded@example.test", "current_plan_type": "free", "plan_type": "plus",
             "plus_trial_eligible": True},
            {"email": "unknown@example.test"},
            {"email": "archived-free@example.test", "archived": True, "plan_type": "free"},
        ])
        client = create_app(auth_code="scope-test").test_client()
        for params, expected in (
            ({"archived": "all", "plus_scope": "plus"}, [historical, current]),
            ({"archived": "0", "plus_scope": "non_plus"}, [unknown, downgraded]),
            ({"archived": "only", "plus_scope": "non_plus"}, [archived_free]),
            ({"archived": "all"}, [archived_free, unknown, downgraded, historical, current]),
        ):
            with self.subTest(params=params):
                for endpoint in ("/api/accounts", "/api/accounts/plan-check-status"):
                    response = client.get(endpoint, query_string={"page": 1, **params},
                                          headers={"X-Auth-Code": "scope-test"})
                    self.assertEqual(200, response.status_code)
                    result = response.get_json()
                    self.assertEqual(expected, [row["id"] for row in result["items"]])
                    self.assertEqual(len(expected), result["total"])
                    if endpoint == "/api/accounts":
                        self.assertEqual(len(expected), sum(row["count"] for row in result["facets"]["plan"]))
                self.assertEqual(len(expected), admin.account_query_count(params))
                facets = admin.account_query_facets(params)
                self.assertEqual(len(expected), sum(row["count"] for row in facets["plan"]))

    def test_failed_recheck_keeps_plus_until_successful_downgrade(self):
        account_id, = record_fixtures.seed_accounts([
            {"email": "changes@example.test", "archived": True, "current_plan_type": "free"},
        ])
        plus = {"archived": "all", "plus_scope": "plus"}
        for result, expected in (
            ({"ok": True, "current_plan_type": "plus"}, 1),
            ({"ok": False, "current_plan_type": "free", "error": "网络超时"}, 1),
            ({"ok": True, "current_plan_type": "free"}, 0),
        ):
            with self.subTest(result=result):
                self.assertTrue(db.update_account_plan_check(acc_id=account_id, result=result))
                self.assertEqual(expected, admin.account_query_count(plus))
        self.assertEqual(1, admin.account_query_count({"archived": "0", "plus_scope": "non_plus"}))

    def test_invalid_plus_scope_is_rejected_by_read_and_bulk_queries(self):
        client = create_app(auth_code="scope-test").test_client()
        for endpoint in ("/api/accounts", "/api/accounts/plan-check-status"):
            response = client.get(endpoint, query_string={"plus_scope": "paid"},
                                  headers={"X-Auth-Code": "scope-test"})
            self.assertEqual(422, response.status_code)
            self.assertEqual("plus_scope", response.get_json()["field"])
        with self.assertRaises(query.AccountQueryError) as error:
            query.normalize_query({"plus_scope": "paid"})
        self.assertEqual("plus_scope", error.exception.field)
