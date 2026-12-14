# -*- coding: utf-8 -*-
"""账号首次入库日及完整套餐优惠总览契约。"""

import unittest

from core.storage import records as rs
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import registration_daily_analytics_row_facts1
from tests.storage.registration_daily_analytics_registrationdailyanalyticstests_cases1 import (
    RegistrationDailyAnalyticsTestsCases1,
)
from tests.storage.registration_daily_analytics_registrationdailyanalyticstests_cases2 import (
    RegistrationDailyAnalyticsTestsCases2,
)
from tests.storage.registration_daily_analytics_registrationdailyanalyticsvalidationtests_cases1 import (
    RegistrationDailyAnalyticsValidationTestsCases1,
)


def _offer(
    plan="plus", kind="discount", *, eligible=True, percentage=50, periods=2, period="month", country="", stale=False
):
    return {
        "plan": plan,
        "kind": kind,
        "eligible": eligible,
        "discount_percentage": percentage,
        "duration_num_periods": periods,
        "duration_period": period,
        "country": country,
        "stale": stale,
    }


def _none_snapshot():
    return {
        "ok": True,
        "promotion_query_snapshot": {"truncated": False},
        "account_promotions": [{"plan": plan, "kind": "none", "eligible": False} for plan in ("plus", "team", "go")],
    }


class RegistrationDailyAnalyticsTests(
    RegistrationDailyAnalyticsTestsCases1, RegistrationDailyAnalyticsTestsCases2, PostgresTestCase
):
    def setUp(self):
        rs.reset_ready()
        registration_daily_analytics_row_facts1.setUp_init_1()

    def _account(self, email, **values):
        return record_fixtures.create_account(
            {
                "email": email,
                "created_at": "2026-11-26T09:00:00",
                **values,
            }
        )

    def _job(self, email, created_at, account_id):
        return record_fixtures.create_registration_job(
            {
                "job_uuid": f"{email}-{created_at}",
                "email": email,
                "created_at": created_at,
                "status": "success",
                "job_type": "registration_resume",
                "account_id": account_id,
            }
        )


class RegistrationDailyAnalyticsValidationTests(RegistrationDailyAnalyticsValidationTestsCases1, unittest.TestCase):
    pass
