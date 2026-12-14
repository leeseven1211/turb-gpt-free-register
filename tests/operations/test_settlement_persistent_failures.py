"""S14 deterministic coordinator faults; no DB/config/remote side effects.

Psycopg exceptions are injected at the local repository seam. These are offline
classification/retention tests and never claim actual PostgreSQL role coverage.
"""
from __future__ import annotations


import os
import unittest










from tests.operations.settlement_persistent_failures_permission_error_retains_cases_1 import PersistentSettlementFaultTestsPart1
from tests.operations.settlement_persistent_failures_conflicting_terminal_and_cases_1 import PersistentSettlementFaultTestsPart2

class PersistentSettlementFaultTests(PersistentSettlementFaultTestsPart1, PersistentSettlementFaultTestsPart2, unittest.TestCase):
    pass




from tests.operations.settlement_persistent_failures_permission_denied_domain_cases_2 import PersistentDomainScannerFaultTestsPart1

class PersistentDomainScannerFaultTests(PersistentDomainScannerFaultTestsPart1, unittest.TestCase):
    pass


from tests.operations.settlement_persistent_failures_wrong_database_domain_cases_3 import PersistentSettlementIdentityBoundaryTestsPart1
from tests.operations.settlement_persistent_failures_support import (
    _Admission,
    _Clock,
    _ORIGINAL_RELEASE_PERMIT,
    _UnknownSqlstate,
)

class PersistentSettlementIdentityBoundaryTests(PersistentSettlementIdentityBoundaryTestsPart1, unittest.TestCase):
    pass


# Root exclusively opts into actual role/permission coverage. An ordinary
# offline import never loads support_pg or private .env.
if os.getenv("SETTLEMENT_DB_TESTS") == "1":
    from contextlib import contextmanager
    from cryptography.fernet import Fernet
    from psycopg import sql
    from tests.support_pg import PostgresTestCase
    from core.operations import task_gateway
    from core.storage.operations import permits, store

    from tests.operations.settlement_persistent_failures_s14_real_role_cases_4 import PersistentSettlementPermissionPostgresTestsPart1

    class PersistentSettlementPermissionPostgresTests(PersistentSettlementPermissionPostgresTestsPart1, PostgresTestCase):
        pass


if __name__ == "__main__":
    unittest.main()
