"""真实PostgreSQL验证批量冻结、幂等、恢复与计数边界。"""

from __future__ import annotations

from tests.support_pg import PostgresTestCase


from tests.bulk.bulk_storage_start_paused_survives_cases import BulkStorageTestsPart1
from tests.bulk.bulk_storage_projection_is_idempotent_cases import BulkStorageTestsPart2
from tests.bulk.bulk_storage_frozen_plan_baseline_cases import BulkStorageTestsPart3
from tests.bulk.bulk_storage_late_old_result_cases import BulkStorageTestsPart4
from tests.bulk.bulk_storage_unchanged_waiting_backoff_cases import BulkStorageTestsPart5

class BulkStorageTests(BulkStorageTestsPart1, BulkStorageTestsPart2, BulkStorageTestsPart3, BulkStorageTestsPart4, BulkStorageTestsPart5, PostgresTestCase):
    pass
