"""额度组合在账号列表、轮询与批量选择中的一致性。"""
from core.storage.accounts import query as query_compiler
from core.accounts import query
from core.storage import admin_repository as repo, postgres, records
from tests.support_pg import PostgresTestCase
from webui.app import create_app
from tests.storage_support import record_fixtures


class AccountQuotaFilterTests(PostgresTestCase):
    def setUp(self):
        records.init()
        self.ids = {}
        samples = {
            "day": {"quota_windows": [{"kind": "daily"}], "quota_status": "success"},
            "five_day": {"quota_windows": [{"kind": "five_hour"}, {"kind": "daily"}]},
            "reordered": {"quota_windows": [{"kind": "daily"}, {"kind": "five_hour"}, {"kind": "daily"}]},
            "saved_failed": {"quota_windows": [{"kind": "daily"}], "quota_status": "failed"},
            "weekly": {"quota_windows": [{"kind": "five_hour"}, {"kind": "weekly"}]},
            "unqueried": {},
            "failed": {"quota_windows": [], "quota_status": "failed", "quota_type": "日限额"},
            "empty": {"quota_windows": [], "quota_status": "success"},
            "pending": {"quota_status": "running"},
            "plan_pending": {"plan_check_status": "queued", "quota_status": "failed"},
            "other": {"quota_windows": [{"kind": "future_window"}]},
            "malformed": {"quota_windows": {"kind": "daily"}},
            "nulls": {"quota_windows": [None, False, 0, ""]},
            "archived": {"archived": True, "quota_windows": [{"kind": "daily"}]},
        }
        for name, values in samples.items():
            self.ids[name] = record_fixtures.create_account({
                "email": f"quota-{name}@example.test", "email_source": "outlook",
                **values,
            })
        self.app = create_app(auth_code="quota-test")
        self.client = self.app.test_client()
        self.headers = {"X-Auth-Code": "quota-test"}

    def listed(self, **filters):
        return repo.list_accounts(repo.PageRequest(page_size=100, filters=filters))

    def test_exact_combinations_and_window_order(self):
        for value, expected in (
            ("daily", {"day", "saved_failed"}),
            ("five_hour+daily", {"five_day", "reordered"}),
            ("five_hour+weekly", {"weekly"}),
            ("other", {"other"}),
        ):
            with self.subTest(value=value):
                result = self.listed(quota=value)
                self.assertEqual({row["id"] for row in result["items"]}, {self.ids[name] for name in expected})

    def test_empty_window_states_match_the_visible_cell(self):
        for value, expected in (
            ("pending", {"pending", "plan_pending"}),
            ("failed", {"failed"}),
            ("empty", {"empty"}),
            ("unqueried", {"unqueried", "malformed", "nulls"}),
        ):
            with self.subTest(value=value):
                self.assertEqual({row["id"] for row in self.listed(quota=value)["items"]},
                                 {self.ids[name] for name in expected})

    def test_multi_selection_pagination_and_polling_keep_the_same_scope(self):
        expected = {self.ids[name] for name in ("day", "saved_failed", "five_day", "reordered")}
        for endpoint in ("/api/accounts", "/api/accounts/plan-check-status"):
            seen = set()
            for page in (1, 2):
                result = self.client.get(endpoint, query_string={
                    "paged": 1, "page": page, "page_size": 2,
                    "quota": "daily,five_hour+daily", "source": "outlook",
                }, headers=self.headers)
                self.assertEqual(result.status_code, 200)
                payload = result.get_json()
                self.assertEqual(payload["total"], 4)
                seen.update(row["id"] for row in payload["items"])
            self.assertEqual(seen, expected)

    def test_quota_facet_excludes_its_own_filter_and_keeps_other_columns(self):
        record_fixtures.update_account(self.ids["weekly"], {"email_source": "icloud_hide"})
        result = self.listed(quota="daily", source="outlook")
        counts = {row["value"]: row["count"] for row in result["facets"]["quota"]}
        self.assertEqual(counts, {"daily": 2, "five_hour+daily": 2, "pending": 2,
                                 "failed": 1, "empty": 1, "unqueried": 3, "other": 1})
        self.assertEqual(result["facets"]["source"], [{"value": "outlook", "count": 2}])
        unfiltered = self.listed()
        self.assertEqual({row["value"]: row["count"] for row in unfiltered["facets"]["quota"]},
                         {**counts, "five_hour+weekly": 1})

    def test_bulk_query_compilation_count_and_facets_match_list(self):
        spec = query.normalize_query({"filters": {"quota": ["daily", "five_hour+daily"]}})
        where, params = query_compiler.compile_query(spec)
        with postgres.connect() as conn:
            selected = {row[0] for row in conn.execute(
                f"SELECT a.id FROM {postgres.qualified('registered_accounts')} a WHERE {where}", params)}
        listed = self.listed(quota="daily,five_hour+daily")
        self.assertEqual(selected, {row["id"] for row in listed["items"]})
        self.assertEqual(repo.account_query_count(spec), 4)
        self.assertEqual(repo.account_query_facets(spec)["quota"], listed["facets"]["quota"])
        self.assertEqual(query.query_hash(spec), query.query_hash({
            "filters": {"quota": ["five_hour+daily", "daily", "daily"]}}))
