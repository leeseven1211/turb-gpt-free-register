"""Exact proxy-child reconciliation through native PostgreSQL entry points.

Only the root's exclusive test slot may enable SETTLEMENT_DB_TESTS.  This module
does not import the PostgreSQL fixture otherwise.

These are storage-directed cases: no callback, browser, provider actor or
carrier is started.  Scoped owner_liveness answers model an already exited
fixture owner; they are not evidence of a real process kill or 900-second
orphan detection.  Pool children, operation rows, receipts, claims and SQL
failures remain real.  Recovery must never call a proxy/provider release.
"""
from __future__ import annotations

import os


if os.getenv("SETTLEMENT_DB_TESTS") == "1":
    import psycopg
    from psycopg import sql
    from psycopg.rows import dict_row

    from core.accounts import operation_results
    from core.operations import settlement
    from core.operations.settlement_contracts import OperationSettlementFenced, seal_intent
    from core.proxy.provider import ProxyLease
    from core.storage import postgres, records
    from core.storage.operations import common, legacy_task_store, permits, settlements, store
    from core.storage.proxy import leases as proxy_leases
    from core.storage.proxy import pool
    from tests.operations.test_settlement_resource_faults import TransactionFault
    from tests.support_pg import PostgresTestCase

    from tests.operations.settlement_proxy_expiry_fixture_cases import ProxyExpirySettlementPostgresTestsPart1
    from tests.operations.settlement_proxy_expiry_terminal_released_or_cases import ProxyExpirySettlementPostgresTestsPart2
    from tests.operations.settlement_proxy_expiry_defer_receipt_keeps_cases import ProxyExpirySettlementPostgresTestsPart3
    from tests.operations.settlement_proxy_expiry_terminal_permit_owner_cases import ProxyExpirySettlementPostgresTestsPart4
    from tests.operations.settlement_proxy_expiry_real_role_denied_cases import ProxyExpirySettlementPostgresTestsPart5

    class ProxyExpirySettlementPostgresTests(ProxyExpirySettlementPostgresTestsPart1, ProxyExpirySettlementPostgresTestsPart2, ProxyExpirySettlementPostgresTestsPart3, ProxyExpirySettlementPostgresTestsPart4, ProxyExpirySettlementPostgresTestsPart5, PostgresTestCase):
        pass
