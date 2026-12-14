from __future__ import annotations


from tests.support_pg import PostgresTestCase
from tests.storage_support import account_record_fixtures
from tests.accounts.account_bulk_submission_accountbulksubmissiontests_cases1 import AccountBulkSubmissionTestsCases1
from tests.accounts.account_bulk_submission_accountbulksubmissiontests_cases2 import AccountBulkSubmissionTestsCases2
from tests.storage_support import account_bulk_submission_scenario


class AccountBulkSubmissionTests(AccountBulkSubmissionTestsCases1, AccountBulkSubmissionTestsCases2, PostgresTestCase):
    def account(self, account_id, **changes):
        return account_record_fixtures.create_account({
            "id": account_id, "email": f"account-{account_id}@example.test", "access_token": "synthetic", **changes,
        })

    def tasks(self):
        return account_bulk_submission_scenario.tasks_database_1()
