"""Codex 受限工作单元保留原事务、动态替换点和提交后通知。"""
from unittest.mock import patch

from core.codex import bulk_submission, operation_service
from core.operations import task_gateway
from core.storage.codex import bulk_submission as storage
from tests.storage_support.codex_submission import assert_restricted_batch, seed_accounts, submission_facts
from tests.support_pg import PostgresTestCase


class CodexSubmissionBoundaryTests(PostgresTestCase):
    def setUp(self):
        self.ids = seed_accounts()
        self.enterContext(patch.object(operation_service, "_config_snapshot", return_value={"oauth_driver": "protocol"}))
        self.enterContext(patch.object(operation_service, "_deployment_unavailable", return_value=None))
        self.enterContext(patch.object(operation_service, "_feature_ready", return_value=(True, "")))

    def test_scope_exposes_domain_methods_and_rejects_use_after_exit(self):
        self.assertTrue(callable(getattr(storage, "submission_scope", None)), "缺少受限受理工作单元")
        with storage.submission_scope() as batch:
            assert_restricted_batch(self, batch)
            self.assertEqual(self.ids, [row["id"] for row in batch.accounts(account_ids=self.ids)])
        with self.assertRaises(RuntimeError):
            batch.accounts(account_ids=self.ids)

    def test_projection_failure_rolls_back_tasks_runs_events_batch_and_account(self):
        before = submission_facts()
        project = storage.project_queued

        def fail_after_projection(*args, **kwargs):
            project(*args, **kwargs)
            raise RuntimeError("fixture-after-projection")

        with patch.object(storage, "project_queued", side_effect=fail_after_projection), \
                patch.object(task_gateway, "notify_dispatch") as notify:
            with self.assertRaisesRegex(RuntimeError, "fixture-after-projection"):
                bulk_submission.submit_reauthorization(account_ids=self.ids)
        self.assertEqual(before, submission_facts())
        notify.assert_not_called()

    def test_success_notifies_once_after_receipts_are_visible(self):
        observed = []
        with patch.object(task_gateway, "notify_dispatch", side_effect=lambda: observed.append(submission_facts())):
            result = bulk_submission.submit_reauthorization(account_ids=self.ids)
        self.assertEqual(2, result["started_count"])
        self.assertEqual(1, len(observed))
        counts, accounts = observed[0]
        self.assertEqual(1, counts["operation_batches"])
        self.assertEqual(2, counts["operation_tasks"])
        self.assertEqual(2, counts["operation_runs"])
        self.assertEqual(2, counts["operation_events"])
        self.assertEqual(["queued", "queued"], [row[1] for row in accounts])


def test_submission_scope_is_a_public_capability():
    assert callable(getattr(storage, "submission_scope", None)), "缺少公开受限受理事务"
