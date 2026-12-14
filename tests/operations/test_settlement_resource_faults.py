"""Exact resource SQL faults; native PostgreSQL cases require root opt-in."""
from __future__ import annotations

import os







from tests.operations.settlement_resource_faults_fault_seam_rollback_cases import test_fault_seam_rollback_occurs_inside_transaction_and_ack_after_commit


from tests.operations.settlement_resource_faults_fault_seam_rollback_cases import test_native_lease_offline_retains_handle_for_three_failures_and_unknown_ack
from tests.operations.settlement_resource_faults_support import (
    ROLLBACK_SQL,
    TransactionFault,
)


if os.getenv("SETTLEMENT_DB_TESTS") == "1":
    from cryptography.fernet import Fernet
    from psycopg.rows import dict_row
    from tests.support_pg import PostgresTestCase
    from config.concurrency import policy_values
    from core.operations import concurrency, settlement, task_gateway as gateway
    from core.storage import postgres, records, runtime_config
    from core.storage.operations import common, permits, settlements, store, legacy_task_store

    from tests.operations.settlement_resource_faults_account_tail_isolation_cases import ResourceFaultNativePostgresTestsPart1
    from tests.operations.settlement_resource_faults_resource_change_notification_cases import ResourceFaultNativePostgresTestsPart2
    from tests.operations.settlement_resource_faults_s04_s05_s13_cases import ResourceFaultNativePostgresTestsPart3

    class ResourceFaultNativePostgresTests(ResourceFaultNativePostgresTestsPart1, ResourceFaultNativePostgresTestsPart2, ResourceFaultNativePostgresTestsPart3, PostgresTestCase):
        pass
