"""补全只等待同账号的活跃注册，不使用历史注册结果阻断。"""
from core.accounts import completion as completion
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures, account_record_hooks


class CompletionRegistrationGuardTests(PostgresTestCase):
    def test_active_registration_matches_account_id_or_normalized_email(self):
        for status in ("pending", "queued", "running", "stopping", "cancelling", "settling", "waiting", "debug_paused"):
            with self.subTest(status=status):
                job_id = record_fixtures.create_registration_job({
                    "job_type": "registration_resume", "status": status,
                    "account_id": 4103, "email": "original@example.test",
                })
                active = completion.active_registration_job(4103, "other@example.test")
                self.assertEqual(job_id, active["id"])
                record_fixtures.update_registration_job(job_id, {"status": "failed"})

        job_id = record_fixtures.create_registration_job({
            "job_type": "registration", "status": "running",
            "account_id": None, "email": "  Original@Example.Test  ",
        })
        self.assertEqual(job_id, completion.active_registration_job(4103, "original@example.test")["id"])

    def test_terminal_history_and_other_accounts_do_not_block(self):
        for status in ("failed", "cancelled", "interrupted", "stopped", "success", "partial_success", "attention_required"):
            record_fixtures.create_registration_job({
                "job_type": "registration", "status": status,
                "account_id": 4103, "email": "original@example.test",
            })
        record_fixtures.create_registration_job({
            "job_type": "registration", "status": "running",
            "account_id": 4104, "email": "another@example.test",
        })
        record_fixtures.create_registration_job({
            "job_type": "twofa_retry", "status": "running",
            "account_id": 4103, "email": "original@example.test",
        })
        self.assertIsNone(completion.active_registration_job(4103, "original@example.test"))

    def test_newer_terminal_job_does_not_hide_an_older_active_registration(self):
        active_id = record_fixtures.create_registration_job({
            "job_type": "registration_resume", "status": "running",
            "account_id": 4103, "email": "original@example.test",
        })
        record_fixtures.create_registration_job({
            "job_type": "registration_resume", "status": "failed",
            "account_id": 4103, "email": "original@example.test",
        })
        self.assertEqual(active_id, completion.active_registration_job(4103, "original@example.test")["id"])

    def test_query_preserves_empty_type_order_and_single_read(self):
        from unittest.mock import patch

        first = record_fixtures.create_registration_job({
            "job_type": "", "status": "running", "account_id": 4103, "email": "",
        })
        latest = record_fixtures.create_registration_job({
            "job_type": "registration_resume", "status": "running", "account_id": 4104,
            "email": "original@example.test",
        })
        with patch.object(account_record_hooks.patch_target(), "list_rows", wraps=account_record_hooks.patch_target().list_rows) as read:
            self.assertEqual(completion.active_registration_job(4103, "original@example.test"),
                             {"id": latest, "status": "running", "job_type": "registration_resume"})
        read.assert_called_once()
        self.assertEqual({"id": first, "status": "running", "job_type": "registration"},
                         completion.active_registration_job(4103, ""))
        self.assertIsNone(completion.active_registration_job(9999, ""))

    def test_service_does_not_construct_table_queries(self):
        import inspect

        source = inspect.getsource(completion.active_registration_job)
        self.assertNotIn("list_rows", source)
        self.assertNotIn("where=", source)
