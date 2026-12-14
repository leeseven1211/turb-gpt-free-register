from __future__ import annotations
from core.accounts import query
from core.storage import admin_repository as repo
from core.storage.accounts import promotion_offers
from core.storage.registration.promotion_presence import promotion_presence_from_snapshot
from tests.storage_support import promotion_snapshot_migration
from tests.storage_support import promotion_offer_query_promotionofferquerytests_cases1_scenario
from tests.storage_support import promotion_offer_query_promotionofferquerytests_cases1_nested_observations1

"""优惠投影查询、旧值兼容和动态分面回归。"""



class PromotionOfferQueryTestsCases1:
    def test_missing_plan_or_kind_never_proves_all_none_in_top_level_or_country(self):
        for name, snapshot in self._incomplete_no_offer_snapshots().items():
            with self.subTest(snapshot=name):
                account_id = self._account(
                    name, current_plan_type="free",
                    plan_last_success_result_json=snapshot,
                )
                self.assertEqual(promotion_presence_from_snapshot(snapshot), "unknown")
                observed_1 = promotion_offer_query_promotionofferquerytests_cases1_nested_observations1.missing_plan_or_kind_never_proves_all_none_in_top_level_or_country_observations_3(account_id)
                self.assertEqual(observed_1, 'unknown')
                result = repo.list_accounts(repo.PageRequest(
                    filters={"id": str(account_id), "promotion": "all_none"},
                ))
                self.assertEqual(result["total"], 0)

    def test_v7_reclassifies_only_incorrect_none_without_changing_facts_and_is_idempotent(self):
        promotion_snapshot_migration.prepare_prior_presence_function()

        invalid_ids = {
            self._account(
                f"legacy-{name}", current_plan_type="free",
                plan_last_success_result_json=snapshot,
                **{promotion_offers.LEGACY_OFFER_DURATION_FIELD: None},
            )
            for name, snapshot in self._incomplete_no_offer_snapshots().items()
        }
        valid_id = self._account(
            "valid-none", current_plan_type="free",
            plan_last_success_result_json=self._no_offer_snapshot(),
            **{promotion_offers.LEGACY_OFFER_DURATION_FIELD: None},
        )
        unknown_id = self._account("unknown-snapshot", current_plan_type="free")
        eligible_id = self._account(
            "eligible-snapshot", current_plan_type="free",
            account_promotions=[self._offer(plan="team", kind="free_trial")],
            plan_last_success_result_json={
                "ok": True,
                "account_promotions": [{"plan": "team", "kind": "free_trial", "eligible": True}],
            },
        )

        def read_rows():
            return promotion_snapshot_migration.snapshot_rows()

        def read_offers():
            return promotion_offer_query_promotionofferquerytests_cases1_scenario.read_offers_database_1()

        before = read_rows()
        before_offers = read_offers()
        self.assertTrue(any(row["account_id"] == eligible_id for row in before_offers))
        self.assertEqual({before[account_id]["presence"] for account_id in invalid_ids}, {"none"})
        self.assertEqual(before[valid_id]["presence"], "none")
        for account_id in invalid_ids | {valid_id}:
            self.assertIn(promotion_offers.LEGACY_OFFER_DURATION_FIELD, before[account_id]["facts"]["data"])
            self.assertIsNone(before[account_id]["facts"]["data"][promotion_offers.LEGACY_OFFER_DURATION_FIELD])
        promotion_snapshot_migration.ensure_record_schema()
        after = read_rows()
        for account_id in invalid_ids:
            with self.subTest(account_id=account_id):
                self.assertEqual(after[account_id]["presence"], "unknown")
                self.assertNotEqual(after[account_id]["row_version"], before[account_id]["row_version"])
                self.assertEqual(after[account_id]["data_text"], before[account_id]["data_text"])
                self.assertEqual(after[account_id]["facts"], before[account_id]["facts"])
        for account_id in (valid_id, unknown_id, eligible_id):
            self.assertEqual(after[account_id], before[account_id])
        self.assertEqual(read_offers(), before_offers)
        result = repo.list_accounts(repo.PageRequest(filters={"promotion": "all_none"}))
        self.assertEqual([row["id"] for row in result["items"]], [valid_id])
        self.assertIsNotNone(promotion_snapshot_migration.v7_migration_record())
        promotion_snapshot_migration.ensure_record_schema()
        self.assertEqual(read_rows(), after)
        self.assertEqual(read_offers(), before_offers)

    def test_all_none_requires_complete_snapshot_across_list_count_status_and_bulk(self):
        confirmed_id = self._account(
            "all-none", current_plan_type="free", email_source="outlook",
            plan_last_success_result_json=self._no_offer_snapshot(),
        )
        failed_id = self._account(
            "all-none-latest-failed", current_plan_type="free", email_source="icloud_hide",
            plan_check_status="failed", plan_last_success_at="2026-11-26T08:00:00",
            plan_last_success_result_json=self._no_offer_snapshot(),
        )
        running_id = self._account(
            "all-none-running", current_plan_type="free", email_source="outlook",
            plan_check_status="running",
            plan_last_success_result_json=self._no_offer_snapshot(),
        )
        team_offer = self._offer(plan="team", kind="free_trial", periods=1, period="month")
        team_snapshot = self._no_offer_snapshot()
        team_snapshot["account_promotions"][2] = team_offer
        team_id = self._account(
            "team-without-plus", current_plan_type="free", email_source="outlook",
            plus_promo_kind="none", account_promotions=[team_offer],
            plan_last_success_result_json=team_snapshot,
        )
        partial_snapshot = self._no_offer_snapshot()
        partial_snapshot["plan_check_partial"] = True
        truncated_snapshot = self._no_offer_snapshot()
        truncated_snapshot["promotion_query_snapshot"]["truncated"] = True
        missing_team_snapshot = self._no_offer_snapshot()
        missing_team_snapshot["account_promotions"].pop()
        for name, snapshot in (
            ("partial", partial_snapshot),
            ("truncated", truncated_snapshot),
            ("missing-team", missing_team_snapshot),
        ):
            self._account(
                name, current_plan_type="free", email_source="outlook",
                plan_last_success_result_json=snapshot,
            )
        self._account("legacy-plus-none", current_plan_type="free", plus_promo_kind="none")
        self._account(
            "archived-all-none", current_plan_type="free", archived=True,
            plan_last_success_result_json=self._no_offer_snapshot(),
        )
        expected = {confirmed_id, failed_id, running_id}
        request = repo.PageRequest(page_size=50, filters={"promotion": "all_none"})
        listed = repo.list_accounts(request)
        self.assertEqual({row["id"] for row in listed["items"]}, expected)
        self.assertEqual(listed["total"], 3)

        spec = query.normalize_query({"filters": {"promotion": ["all_none"]}})
        self.assertEqual(repo.account_query_count(spec), 3)
        statuses = repo.list_account_statuses(request)
        self.assertEqual(statuses["total"], 3)
        self.assertEqual({row["id"] for row in statuses["items"]}, expected)
        facets = repo.account_query_facets(spec)
        self.assertEqual(
            {item["value"]: item["count"] for item in facets["source"]},
            {"outlook": 2, "icloud_hide": 1},
        )
        team_key = promotion_offers.offer_key("team", "free_trial", None, 1, "month")
        combined = repo.list_accounts(repo.PageRequest(
            page_size=50, filters={"promotion": f"all_none,{team_key}"},
        ))
        self.assertEqual({row["id"] for row in combined["items"]}, expected | {team_id})
        self.assertEqual(repo.account_query_count(query.normalize_query({
            "filters": {"promotion": ["all_none", team_key]},
        })), 4)

    def test_all_none_facets_follow_other_columns_in_grouped_search_and_bulk_paths(self):
        self._account(
            "all-none-outlook", current_plan_type="free", email_source="outlook",
            plan_last_success_result_json=self._no_offer_snapshot(),
        )
        self._account(
            "all-none-icloud", current_plan_type="free", email_source="icloud_hide",
            plan_last_success_result_json=self._no_offer_snapshot(),
        )
        team_offer = self._offer(plan="team", kind="free_trial", periods=1, period="month")
        team_id = self._account(
            "team", current_plan_type="free", email_source="outlook",
            account_promotions=[team_offer],
        )
        self._account(
            "archived-all-none", current_plan_type="free", archived=True,
            plan_last_success_result_json=self._no_offer_snapshot(),
        )
        grouped = repo.list_accounts(repo.PageRequest(page_size=1))
        grouped_counts = {
            item["value"]: item["count"] for item in grouped["facets"]["promotion"]
        }
        self.assertEqual(grouped_counts.get("all_none"), 2)
        searched = repo.list_accounts(
            repo.PageRequest(page_size=1), q="promotion-query",
        )
        search_counts = {
            item["value"]: item["count"] for item in searched["facets"]["promotion"]
        }
        self.assertEqual(search_counts.get("all_none"), 2)

        team_key = promotion_offers.offer_key("team", "free_trial", None, 1, "month")
        filters = {"source": "outlook", "promotion": team_key}
        listed = repo.list_accounts(repo.PageRequest(page_size=1, filters=filters))
        self.assertEqual([row["id"] for row in listed["items"]], [team_id])
        list_counts = {
            item["value"]: item["count"] for item in listed["facets"]["promotion"]
        }
        self.assertEqual(list_counts.get("all_none"), 1)
        facets = repo.account_query_facets(query.normalize_query({"filters": filters}))
        bulk_counts = {item["value"]: item["count"] for item in facets["promotion"]}
        self.assertEqual(bulk_counts.get("all_none"), 1)
        self.assertEqual(
            {item["value"]: item["count"] for item in facets["source"]},
            {"outlook": 1},
        )
