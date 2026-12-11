"""重跑受理、原批次、入口路径和原身份用例。"""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from core import db
from core.registration import service as registration_service


class JobProgressRetrySubmissionCases:
    def test_partial_success_can_create_codex_retry_job(self):
        with tempfile.TemporaryDirectory() as td:
            patches = self._storage_patches(Path(td))
            with patches[0], patches[1]:
                source = db.create_job("icloud_hide")
                db.update_job(
                    source["id"],
                    status="partial_success",
                    email="demo@example.com",
                    account_id=42,
                )

                retry, created = db.create_retry_job(
                    source["id"],
                    job_type="codex_retry",
                    email_source="icloud_hide",
                    email="demo@example.com",
                    account_id=42,
                    batch_id="retry-batch-demo",
                    batch_index=2,
                    batch_size=3,
                    batch_workers=4,
                )

                self.assertTrue(created)
                self.assertEqual(retry["retry_action"], "codex")
                self.assertEqual(retry["parent_job_id"], source["id"])
                self.assertEqual(retry["batch_id"], "retry-batch-demo")
                self.assertEqual(retry["batch_index"], 2)
                self.assertEqual(retry["batch_size"], 3)
                self.assertEqual(retry["batch_workers"], 4)

    def test_request_unknown_can_create_registration_retry_job_without_email(self):
        with tempfile.TemporaryDirectory() as td:
            patches = self._storage_patches(Path(td))
            with patches[0], patches[1]:
                source = db.create_job("icloud_hide")
                db.update_job(source["id"], status="request_unknown")

                retry, created = db.create_retry_job(
                    source["id"],
                    job_type="registration",
                    email_source="icloud_hide",
                    email=None,
                )

                self.assertTrue(created)
                self.assertEqual("registration", retry["retry_action"])
                self.assertIsNone(retry["email"])

    def test_service_retry_inherits_original_batch_slot(self):
        source = {
            "id": 21, "status": "partial_success", "job_type": "registration",
            "attempt_id": 70, "account_id": 44,
            "batch_id": "original-batch", "batch_index": 7, "batch_size": 10,
            "batch_workers": 5, "email_source": "icloud_hide", "email": "pending@example.com",
        }
        account = {
            "id": 44, "email": "pending@example.com", "access_token": "",
            "extra_json": '{"registration_checkpoint":"email_verification_pending","registration_password":"Password!123"}',
        }
        retry_row = {
            "id": 22, "status": "pending", "job_type": "registration_resume",
            "batch_id": "original-batch", "batch_index": 7, "batch_size": 10,
            "batch_workers": 5, "log_file": "/tmp/retry.log",
        }
        executor = unittest.mock.Mock()
        with (
            patch.object(db, "get_job", return_value=source),
            patch.object(registration_service, "get_retry_info", return_value={
                "retryable": True, "retry_action": "registration_resume",
            }),
            patch.object(registration_service, "_account_for_job", return_value=account),
            patch.object(registration_service, "_read_linked_attempt_for_job", return_value=({
                "id": 70, "source_root_job_id": 21, "account_id": 44,
                "email_snapshot": "pending@example.com", "checkpoint": "otp_started",
                "target_status": "email_verification_pending",
            }, False)),
            patch.object(db, "create_retry_job", return_value=(retry_row, True)) as create_retry,
            patch.object(registration_service, "get_executor", return_value=executor),
            patch.object(registration_service, "_enqueue_job") as enqueue,
        ):
            result = registration_service.retry_job(21)

        self.assertTrue(result["ok"])
        kwargs = create_retry.call_args.kwargs
        self.assertEqual(kwargs["batch_id"], "original-batch")
        self.assertEqual(kwargs["batch_index"], 7)
        self.assertEqual(kwargs["batch_size"], 10)
        self.assertEqual(kwargs["batch_workers"], 5)
        enqueue.assert_called_once_with(22, account_task_id=None)

    def test_service_retry_registration_preserves_source_email(self):
        source = {
            "id": 31, "status": "failed", "job_type": "registration",
            "batch_id": "original-batch", "batch_index": 3, "batch_size": 10,
            "batch_workers": 4, "email_source": "icloud_hide", "email": "held@example.com",
        }
        retry_row = {
            "id": 32, "status": "pending", "job_type": "registration",
            "batch_id": "original-batch", "batch_index": 3, "batch_size": 10,
            "batch_workers": 4, "log_file": "/tmp/retry.log",
        }
        executor = unittest.mock.Mock()
        with (
            patch.object(db, "get_job", return_value=source),
            patch.object(registration_service, "get_retry_info", return_value={
                "retryable": True, "retry_action": "registration",
            }),
            patch.object(registration_service, "_account_for_job", return_value=None),
            patch.object(db, "create_retry_job", return_value=(retry_row, True)) as create_retry,
            patch.object(registration_service, "get_executor", return_value=executor),
            patch.object(registration_service, "_enqueue_job") as enqueue,
        ):
            result = registration_service.retry_job(31)

        self.assertTrue(result["ok"])
        kwargs = create_retry.call_args.kwargs
        self.assertEqual(kwargs["job_type"], "registration")
        self.assertEqual(kwargs["email"], "held@example.com")
        self.assertIsNone(kwargs["account_id"])
        enqueue.assert_called_once_with(32, account_task_id=None)
