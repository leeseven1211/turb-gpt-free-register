"""账号入口只适配原注册任务，不另建注册流程。"""
import uuid

from core.storage import registration
from tests.support_pg import PostgresTestCase
from webui.app import create_app
from tests.storage_support import account_record_fixtures
from tests.storage_support import account_record_access
from tests.accounts.account_registration_retry_accountregistrationretrytests_cases1 import AccountRegistrationRetryTestsCases1
from tests.accounts.account_registration_retry_accountregistrationretrytests_cases2 import AccountRegistrationRetryTestsCases2
from tests.storage_support import account_registration_retry_scenario


class AccountRegistrationRetryTests(AccountRegistrationRetryTestsCases1, AccountRegistrationRetryTestsCases2, PostgresTestCase):
    def setUp(self):
        account_record_access.initialize_record_schema()
        registration.init()
        self.client = create_app(auth_code="retry-test").test_client()
        self.headers = {"X-Auth-Code": "retry-test"}

    def _account(self, email="pending@example.test", **changes):
        return account_record_fixtures.create_account({
            "email": email, "access_token": "", "codex_status": "failed",
            "extra_json": {"registration_checkpoint": "email_verification_pending", "account_password": "private-password"},
            **changes,
        })

    def _chain(self, account_id, *, email="pending@example.test", job_account=True, status="failed"):
        job_id = account_record_fixtures.create_registration_job({
            "job_uuid": str(uuid.uuid4()), "job_type": "registration", "email": email,
            "email_source": "outlook", "account_id": account_id if job_account else None,
            "status": status,
        })
        attempt = registration.create_attempt(email, email_source="outlook", root_job_id=job_id)
        account_registration_retry_scenario._chain_database_3(account_id, attempt)
        account_record_fixtures.update_registration_job(job_id, {"attempt_id": attempt["id"]})
        return job_id, attempt["id"]

    def _child(self, root, attempt, account_id, *, status="failed"):
        return account_record_fixtures.create_registration_job({
            "job_uuid": str(uuid.uuid4()), "job_type": "registration_resume",
            "root_job_id": root, "parent_job_id": root, "attempt_id": attempt,
            "account_id": account_id, "email": "pending@example.test", "email_source": "outlook",
            "status": status,
        })

    def _projection(self, account_id):
        response = self.client.get("/api/accounts", query_string={"paged": 1}, headers=self.headers)
        self.assertEqual(200, response.status_code)
        row = next(row for row in response.get_json()["items"] if row["id"] == account_id)
        return row.get("registration_retry")

    def _post(self, account_id):
        return self.client.post(f"/api/accounts/{account_id}/registration-retry", json={}, headers=self.headers)
