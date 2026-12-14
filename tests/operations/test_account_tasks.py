"""账号操作的状态、补全、登录、回执与 API 行为回归。"""
import unittest
from tests.support_pg import PostgresTestCase
from tests.operations.account_task_deactivation_cases import AccountCompletionDeactivationTests
from tests.operations.account_task_legacy_store_cases import AccountTaskStoreTests
from tests.operations.account_task_token_service_cases import TokenRefreshServiceTests
from tests.operations.account_task_status_cases import AccountStatusTests
from tests.operations.account_task_login_cases import AccountActionLoginTests
from tests.operations.account_task_codex_retry_cases import CodexRetryCases
from tests.operations.account_task_codex_setup_cases import CodexSetupCases
from tests.operations.account_task_codex_auth_cases import CodexAuthCases
from tests.operations.account_task_codex_worker_cases import CodexWorkerCases


class CodexRetryTaskTests(CodexRetryCases, CodexSetupCases, CodexAuthCases, CodexWorkerCases, unittest.TestCase):
    pass

from tests.operations.account_task_receipt_api_cases import AccountReceiptApiCases
from tests.operations.account_task_bulk_api_cases import AccountBulkApiCases
from tests.operations.account_task_driver_api_cases import AccountDriverApiCases
from tests.operations.account_task_codex_api_cases import AccountCodexApiCases


class AccountTaskApiTests(AccountReceiptApiCases, AccountBulkApiCases, AccountDriverApiCases, AccountCodexApiCases, PostgresTestCase):
    pass


if __name__ == "__main__":
    unittest.main()
