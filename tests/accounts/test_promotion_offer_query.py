# -*- coding: utf-8 -*-
"""优惠投影查询、旧值兼容和动态分面回归。"""
from __future__ import annotations


from tests.support_pg import PostgresTestCase
from tests.storage_support import account_record_fixtures
from tests.storage_support import account_record_access, promotion_records
from tests.accounts.promotion_offer_query_promotionofferquerytests_cases1 import PromotionOfferQueryTestsCases1
from tests.accounts.promotion_offer_query_promotionofferquerytests_cases2 import PromotionOfferQueryTestsCases2


class PromotionOfferQueryTests(PromotionOfferQueryTestsCases1, PromotionOfferQueryTestsCases2, PostgresTestCase):
    def setUp(self):
        account_record_access.reset_record_schema_cache()
        account_record_access.initialize_record_schema()
        promotion_records.rebuild_offers()
        self.ids = {}

    def _account(self, name: str, **values) -> int:
        account_id = account_record_fixtures.create_account({
            "email": f"promotion-query-{name}@example.test",
            "created_at": "2026-11-26T08:00:00",
            "updated_at": "2026-11-26T08:00:00",
            "plan_check_status": "success",
            "plan_check_ok": True,
            "current_plan_type": "plus",
            **values,
        })
        self.ids[name] = account_id
        return account_id

    @staticmethod
    def _offer(
        *, country: str = "", plan: str, kind: str, eligible: bool = True,
        percentage=None, periods=None, period=None,
    ) -> dict:
        return {
            "country": country,
            "plan": plan,
            "kind": kind,
            "eligible": eligible,
            "discount_percentage": percentage,
            "duration_num_periods": periods,
            "duration_period": period,
        }

    @staticmethod
    def _no_offer_snapshot() -> dict:
        return {
            "ok": True,
            "account_promotions": [
                {"plan": "go", "kind": "none", "eligible": False},
                {"plan": "plus", "kind": "none", "eligible": False},
                {"plan": "team", "kind": "none", "eligible": False},
            ],
            "promotion_query_snapshot": {"truncated": False},
        }

    def _incomplete_no_offer_snapshots(self) -> dict[str, dict]:
        missing_kind = self._no_offer_snapshot()
        del missing_kind["account_promotions"][2]["kind"]
        missing_plan = self._no_offer_snapshot()
        missing_plan["account_promotions"].append({"kind": "none", "eligible": False})
        snapshots = {"missing-kind": missing_kind, "missing-plan": missing_plan}
        for name, result in list(snapshots.items()):
            snapshots[f"country-{name}"] = {
                **self._no_offer_snapshot(), "plan_check_countries": ["JP"],
                "plan_check_partial": False,
                "plan_check_country_results": [
                    {"country": "JP", "status": "success", "result": result},
                ],
            }
        return snapshots
