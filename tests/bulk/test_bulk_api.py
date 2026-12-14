"""通过真实Flask和隔离PostgreSQL验证批次受理与固定范围。"""
from __future__ import annotations


from tests.support_pg import PostgresTestCase


from tests.bulk.bulk_api_create_paused_and_cases import BulkApiTestsPart1
from tests.bulk.bulk_api_get_does_not_cases import BulkApiTestsPart2

class BulkApiTests(BulkApiTestsPart1, BulkApiTestsPart2, PostgresTestCase):
    pass
