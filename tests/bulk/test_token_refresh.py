"""批量 AT 刷新沿用既有认证与回执边界，仅在独立 schema 使用合成材料。"""
from unittest import TestCase

from tests.support_pg import PostgresTestCase


from tests.bulk.token_refresh_only_current_refresh_cases_1 import TokenRefreshResultTestsPart1

class TokenRefreshResultTests(TokenRefreshResultTestsPart1, TestCase):
    pass


from tests.bulk.token_refresh_submission_freezes_driver_cases_2 import TokenRefreshStoreTestsPart1
from tests.bulk.token_refresh_historical_receipt_failure_cases_2 import TokenRefreshStoreTestsPart2

class TokenRefreshStoreTests(TokenRefreshStoreTestsPart1, TokenRefreshStoreTestsPart2, PostgresTestCase):
    pass
