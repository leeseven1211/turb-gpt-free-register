"""账号只读查询复用与缓存失效的 PostgreSQL 行为回归。"""
from datetime import timedelta
from unittest.mock import patch

from core.storage import admin_repository as repo
from core.storage.accounts import listing, listing_facets, status_listing
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import account_record_access, account_read_probe


class AccountReadPerformanceTests(PostgresTestCase):
    def setUp(self):
        account_record_access.initialize_record_schema()
        repo.clear_account_facet_cache()
        self.ids = [record_fixtures.create_account({
            "email": f"read-performance-{index}@example.test",
            "email_source": "outlook" if index == 0 else "icloud_hide",
            "plan_type": "free", "updated_at": "2026-12-01T00:00:00+00:00",
            "last_password_auth_status": "change_required" if index < 3 else "verified",
            "quota_windows": [{"kind": "daily"}], "quota_status": "failed",
        }) for index in range(4)]

    def test_empty_count_skips_page_query_for_list_and_polling(self):
        request = repo.PageRequest(filters={"source": "missing"})
        with (
            patch.object(listing, "_account_page_sql", side_effect=AssertionError("空结果重复分页")),
            patch.object(status_listing, "_account_page_sql", side_effect=AssertionError("空结果重复分页")),
        ):
            listed = repo.list_accounts(request, include_facets=False)
            polled = repo.list_account_statuses(request, compact=True)
        for result in (listed, polled):
            self.assertEqual((result["total"], result["items"]), (0, []))

    def test_empty_facets_are_cached_and_fixed_timestamp_base_changes_invalidate(self):
        request = repo.PageRequest(filters={"source": "missing"})
        with patch.object(listing, "_facet_dict", wraps=listing._facet_dict) as aggregate:
            first = repo.list_accounts(request)
            self.assertEqual(repo.list_accounts(request), first)
            self.assertEqual(aggregate.call_count, 1)
            record_fixtures.update_account(self.ids[1], {
                "email_source": "new_provider", "updated_at": "2026-12-01T00:00:00+00:00",
            })
            changed = repo.list_accounts(request)
            self.assertEqual(changed["total"], 0)
            self.assertEqual(aggregate.call_count, 2)
        self.assertIn({"value": "new_provider", "count": 1}, changed["facets"]["source"])

    def test_nonmatching_change_invalidates_nonempty_self_excluded_facets(self):
        request = repo.PageRequest(filters={"source": "outlook"})
        first = repo.list_accounts(request)
        record_fixtures.update_account(self.ids[1], {
            "email_source": "new_provider", "updated_at": "2026-12-01T00:00:00+00:00",
        })
        changed = repo.list_accounts(request)
        self.assertEqual(changed["total"], first["total"])
        self.assertEqual(changed["revision"], first["revision"])
        self.assertIn({"value": "new_provider", "count": 1}, changed["facets"]["source"])

    def test_token_natural_expiry_invalidates_facets_without_an_account_write(self):
        request = repo.PageRequest(filters={"token": "expired"})
        with account_read_probe.read_only_snapshot() as earlier_transaction:
            earlier_time = earlier_transaction.now()
            # 两次列表读取之间不写账号；旧事务固定在到期前，新事务自然处于到期后。
            record_fixtures.update_account(self.ids[0], {
                "access_token": "fixture-expiring-token",
                "token_expires_at": (earlier_time + timedelta(microseconds=1)).isoformat(),
            })

            with patch.object(listing, "_connect", side_effect=earlier_transaction.connection):
                first = repo.list_accounts(request)
            self.assertEqual((first["total"], first["items"]), (0, []))
            self.assertIn({"value": "has", "count": 1}, first["facets"]["token"])
            before_version = earlier_transaction.account_version(self.ids[0])
        after_expiry = repo.list_accounts(request)
        self.assertEqual(after_expiry["total"], 1)
        self.assertEqual([row["id"] for row in after_expiry["items"]], [self.ids[0]])
        self.assertEqual(after_expiry["facets"].get("source", []), [{"value": "outlook", "count": 1}])
        self.assertIn({"value": "expired", "count": 1}, after_expiry["facets"]["token"])
        after_version = account_read_probe.account_version(self.ids[0])
        self.assertEqual(before_version, after_version)

    def test_password_count_and_page_evaluate_one_matching_query(self):
        capture = account_read_probe.QueryCapture()
        statements = capture.statements

        request = repo.PageRequest(page=2, page_size=2, filters={"password": "change_required"})
        for owner, reader, options in (
            (listing, repo.list_accounts, {"include_facets": True}),
            (listing, repo.list_accounts, {"include_facets": False}),
            (status_listing, repo.list_account_statuses, {"compact": True}),
        ):
            statements.clear()
            with patch.object(owner, "_connect", side_effect=capture.connection):
                result = reader(request, **options)
            self.assertEqual(result["total"], 3)
            self.assertEqual([row["id"] for row in result["items"]], [self.ids[0]])
            # 密码事实已在写入时投影；分页和统计共享基集，读取时不再解包账号 JSON。
            self.assertEqual(sum("jsonb_to_record" in query for query in statements), 0)
            self.assertEqual(sum("WITH password_seed AS MATERIALIZED" in query
                                 or "WITH matched AS MATERIALIZED" in query for query in statements), 1)
            self.assertIn("SET LOCAL jit = off", statements)

    def test_password_out_of_range_preserves_summary_and_no_match_stays_empty(self):
        request = repo.PageRequest(page=99, page_size=2, filters={"password": "change_required"})
        for reader, options in ((repo.list_accounts, {"include_facets": False}),
                                (repo.list_account_statuses, {"compact": True})):
            result = reader(request, **options)
            self.assertEqual((result["total"], result["items"], result["page"]), (3, [], 99))
        for account_id in self.ids:
            record_fixtures.update_account(account_id, {"last_password_auth_status": "verified"})
        for reader, options in ((repo.list_accounts, {"include_facets": False}),
                                (repo.list_account_statuses, {"compact": True})):
            result = reader(request, **options)
            self.assertEqual((result["total"], result["items"]), (0, []))

    def test_password_combined_facets_preserve_the_general_query_payload(self):
        record_fixtures.update_account(self.ids[0], {
            "access_token": "fixture-token", "token_expires_at": "2000-01-01T00:00:00+00:00",
            "registration_driver": "protocol_oss_2", "email_invalid": True,
            "plus_promo_kind": "free_trial", "plus_trial_eligible": True,
            "account_promotions": [{"plan": "plus", "kind": "free_trial", "eligible": True,
                                    "discount_percentage": 100, "duration_num_periods": 1,
                                    "duration_period": "month"}],
        })
        record_fixtures.update_account(self.ids[1], {
            "quota_windows": [{"kind": "five_hour"}, {"kind": "daily"}],
            "plan_type": "plus", "archived": True,
        })
        record_fixtures.create_registration_job({
            "job_uuid": "read-performance-driver-fallback", "account_id": self.ids[2],
            "job_type": "registration_resume", "data": {"config_snapshot": {"registration_driver": "roxy_oss"}},
        })
        for archived in ("0", "all"):
            for page in (1, 2, 99):
                with self.subTest(archived=archived, page=page):
                    request = repo.PageRequest(page=page, page_size=1, filters={"password": "change_required"})
                    repo.clear_account_facet_cache()
                    with patch.object(listing_facets, "_account_password_combined_facets_eligible", return_value=False):
                        expected = repo.list_accounts(request, archived=archived)
                    actual = repo.list_accounts(request, archived=archived)
                    self.assertEqual(actual, expected)
        for account_id in self.ids:
            record_fixtures.update_account(account_id, {"last_password_auth_status": "verified"})
        repo.clear_account_facet_cache()
        request = repo.PageRequest(filters={"password": "change_required"})
        with patch.object(listing_facets, "_account_password_combined_facets_eligible", return_value=False):
            expected = repo.list_accounts(request)
        self.assertEqual(repo.list_accounts(request), expected)

    def test_jit_setting_is_restored_after_the_read_transaction(self):
        def verify_restore(before, after):
            self.assertEqual(after, before)

        observer = account_read_probe.JitObserver(verify_restore)
        with (
            patch.object(listing, "_connect", side_effect=observer.connection),
            patch.object(status_listing, "_connect", side_effect=observer.connection),
        ):
            repo.list_accounts(repo.PageRequest(), include_facets=False)
            repo.list_account_statuses(repo.PageRequest(), compact=True)
        self.assertEqual(observer.observed, ["off", "off"])
