"""管理仓储集成测试的固定样本和 SQL 观测器。"""

from core import db
from core.storage import records as rs
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures


class _QueryCounter:
    def __init__(self):
        self.count = 0
        self.queries = []

    def __enter__(self):
        import psycopg
        self._original = psycopg.Cursor.execute
        counter = self

        def execute(cursor, query, params=None, **kwargs):
            counter.count += 1
            counter.queries.append(str(query))
            return counter._original(cursor, query, params, **kwargs)

        psycopg.Cursor.execute = execute
        return self

    def __exit__(self, *_exc):
        import psycopg
        psycopg.Cursor.execute = self._original
        return False


class AdminRepositoryFixture(PostgresTestCase):
    def setUp(self):
        rs.reset_ready()
        rs.init()
        self.account_ids = []
        for index in range(30):
            self.account_ids.append(record_fixtures.create_account({
                "email": f"user{index}@example.test",
                "email_source": "icloud_hide" if index % 2 else "outlook",
                "current_plan_type": "plus" if index % 3 == 0 else "free",
                "plan_check_status": "success",
                "plus_promo_kind": "free_trial" if index % 4 == 0 else "none",
                "plus_trial_eligible": index % 4 == 0,
                "codex_status": "success" if index % 2 else "failed",
                "access_token": f"token-{index}" if index % 2 else "",
                "totp_secret": "totp" if index % 2 else "",
                "password": "password" if index % 2 else "",
            }))
        for index in range(45):
            record_fixtures.create_registration_job({
                "job_uuid": f"job-{index}",
                "email": f"user{index % 30}@example.test",
                "account_id": self.account_ids[index % 30] if index % 2 else None,
                "root_job_id": index + 1,
                "status": "failed" if index % 2 else "success",
                "email_source": "icloud_hide",
                "batch_id": "latest-batch" if index >= 40 else "older-batch",
                "batch_index": index,
            })
        record_fixtures.create_outlook_mailbox({"email": "pool1@example.test", "status": "available", "password": "secret"})
        record_fixtures.create_domain_mailbox({"email": "pool2@example.test", "status": "used", "code_url": "https://secret.test"})
        record_fixtures.create_icloud_mailbox({"email": "pool3@example.test", "status": "available", "account_id": "hme-1"})
        db.save_codex_credential_record(
            "codex-user1.json",
            {"email": "user1@example.test", "type": "codex", "access_token": "secret-token"},
        )
