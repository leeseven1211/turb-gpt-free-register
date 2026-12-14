"""RegistrationDailyAnalyticsValidationTests 的分组测试；原测试类保留收集身份和生命周期。"""

from datetime import datetime
from core.storage.registration import analytics


class RegistrationDailyAnalyticsValidationTestsCases1:
    def test_date_range_is_bounded_and_has_stable_error_codes(self):
        cases = (
            ({"date_from": "2026-11-27", "date_to": "2026-11-26"}, "date_range_reversed"),
            ({"date_from": "2026-02-30", "date_to": "2026-02-30"}, "date_invalid"),
            ({"date_from": "2025-01-01", "date_to": "2026-01-02"}, "date_range_too_large"),
            ({"date_to": "0001-01-01"}, "date_invalid"),
            ({"date_from": "9999-12-31"}, "date_invalid"),
            ({"recent_data_days": "5"}, "recent_data_days_invalid"),
            ({"recent_data_days": "3.0"}, "recent_data_days_invalid"),
            ({"recent_data_days": True}, "recent_data_days_invalid"),
            ({"recent_data_days": "3", "date_from": "2026-11-26"}, "date_mode_conflict"),
            ({"recent_data_days": 3, "date_to": "2026-11-26"}, "date_mode_conflict"),
        )
        for values, code in cases:
            with self.subTest(values=values):
                with self.assertRaises(analytics.RegistrationDailyAnalyticsError) as raised:
                    analytics.registration_daily_analytics(**values)
                self.assertEqual(raised.exception.error_code, code)

    def test_default_and_one_sided_ranges_use_three_beijing_dates(self):
        self.assertEqual(
            analytics.normalize_registration_date_range(now=datetime(2026, 11, 26, 1)), ("2026-11-24", "2026-11-26")
        )
        self.assertEqual(
            analytics.normalize_registration_date_range(date_to="2026-11-26"), ("2026-11-24", "2026-11-26")
        )
        self.assertEqual(
            analytics.normalize_registration_date_range(date_from="2026-11-24"), ("2026-11-24", "2026-11-26")
        )
