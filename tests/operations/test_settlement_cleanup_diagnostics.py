"""S14 storage-return diagnostics, without configuration, DB or process I/O.

The real storage dispatcher/coordinator remain under test. Only the repository
claim/completion and typed action I/O seams are replaced with controlled rows.
Root owns genuine PostgreSQL permissions/CAS and restart acceptance.
"""
import unittest








from tests.operations.settlement_cleanup_diagnostics_action_permission_return_cases_1 import CleanupDiagnosticTestsPart1

class CleanupDiagnosticTests(CleanupDiagnosticTestsPart1, unittest.TestCase):
    pass




from tests.operations.settlement_cleanup_diagnostics_owner_loss_shutdown_cases_2 import CleanupScannerDiagnosticTestsPart1
from tests.operations.settlement_cleanup_diagnostics_owner_loss_shutdown_cases_2_2 import CleanupScannerDiagnosticTestsPart2
from tests.operations.settlement_cleanup_diagnostics_nonblocking_handedoff_error_cases_2 import CleanupScannerDiagnosticTestsPart3

class CleanupScannerDiagnosticTests(CleanupScannerDiagnosticTestsPart1, CleanupScannerDiagnosticTestsPart2, CleanupScannerDiagnosticTestsPart3, unittest.TestCase):
    pass


from tests.operations.settlement_cleanup_diagnostics_changed_original_identity_cases_3 import CleanupRetryRepositoryTestsPart1
from tests.operations.settlement_cleanup_diagnostics_support import (
    _Admission,
    domain_for,
    job_for,
)

class CleanupRetryRepositoryTests(CleanupRetryRepositoryTestsPart1, unittest.TestCase):
    pass


if __name__ == "__main__":
    unittest.main()
