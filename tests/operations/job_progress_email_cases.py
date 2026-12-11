"""原邮箱保留、批次邮箱领取和账号身份匹配用例。"""

import tempfile
from pathlib import Path
from unittest.mock import ANY, patch
from core import db
from core.registration import service as registration_service


class JobProgressEmailCases:
    def test_new_domain_email_is_reserved_for_original_retry_chain(self):
        email = "retry-domain@example.test"

        row = db.claim_next_domain_email(email)

        self.assertEqual(row["email"], email)
        self.assertEqual(row["status"], "used")
        self.assertEqual(db.get_domain_email_by_email(email)["status"], "used")

    def test_registration_batch_email_claim_is_unique_but_cross_batch_reusable(self):
        with tempfile.TemporaryDirectory() as td:
            patches = self._storage_patches(Path(td))
            with patches[0], patches[1]:
                self.assertTrue(
                    db.claim_registration_batch_email(
                        "batch-a", "Same@Example.com", job_id=1, email_source="icloud_hide"
                    )
                )
                self.assertFalse(
                    db.claim_registration_batch_email(
                        "batch-a", "same@example.com", job_id=2, email_source="icloud_hide"
                    )
                )
                self.assertTrue(
                    db.claim_registration_batch_email(
                        "batch-b", "same@example.com", job_id=3, email_source="icloud_hide"
                    )
                )

    def test_registration_batch_email_claim_blocks_existing_job_email(self):
        with tempfile.TemporaryDirectory() as td:
            patches = self._storage_patches(Path(td))
            with patches[0], patches[1]:
                job = db.create_job("icloud_hide", batch_id="batch-existing")
                db.update_job(job["id"], email="already@example.com")
                self.assertFalse(
                    db.claim_registration_batch_email(
                        "batch-existing", "already@example.com", job_id=job["id"] + 1
                    )
                )

    def test_prepare_registration_args_releases_duplicate_candidate_after_new_claim(self):
        from config import email as email_config, register as register_config

        with (
            patch.object(register_config, "REGISTER_EMAIL", ""),
            patch.object(email_config, "USE_EMAIL_SERVICE", True),
            patch.object(registration_service, "_random_display_name", return_value="Test User"),
            patch("core.registration.profile_utils.generate_random_birthday", return_value="1990-01-01"),
            patch("core.email.provider.acquire_email", side_effect=["same@example.com", "new@example.com"]),
            patch.object(db, "claim_registration_batch_email", side_effect=[False, True]),
            patch("core.email.provider.release_email") as release_email,
        ):
            result = registration_service._prepare_registration_args(
                "icloud_hide", batch_id="batch-a", job_id=2
            )

        self.assertEqual(result, ("new@example.com", "Test User", "1990-01-01"))
        release_email.assert_called_once_with(
            "same@example.com", status="available", note=ANY
        )

    def test_prepare_registration_args_passes_batch_to_email_provider(self):
        from config import email as email_config, register as register_config

        acquired = []

        def acquire_email(source, *, batch_id=None, job_id=None):
            acquired.append((source, batch_id, job_id))
            return "fresh@example.com"

        with (
            patch.object(register_config, "REGISTER_EMAIL", ""),
            patch.object(email_config, "USE_EMAIL_SERVICE", True),
            patch.object(registration_service, "_random_display_name", return_value="Test User"),
            patch("core.registration.profile_utils.generate_random_birthday", return_value="1990-01-01"),
            patch("core.email.provider.acquire_email", side_effect=acquire_email),
            patch.object(db, "claim_registration_batch_email", return_value=True),
        ):
            result = registration_service._prepare_registration_args(
                "icloud_hide", batch_id="batch-a", job_id=2
            )

        self.assertEqual(result, ("fresh@example.com", "Test User", "1990-01-01"))
        self.assertEqual(acquired, [("icloud_hide", "batch-a", 2)])

    def test_prepare_registration_args_stops_if_provider_repeats_rejected_email(self):
        from config import email as email_config, register as register_config

        with (
            patch.object(register_config, "REGISTER_EMAIL", ""),
            patch.object(email_config, "USE_EMAIL_SERVICE", True),
            patch.object(registration_service, "_random_display_name", return_value="Test User"),
            patch("core.registration.profile_utils.generate_random_birthday", return_value="1990-01-01"),
            patch("core.email.provider.acquire_email", side_effect=["same@example.com", "SAME@example.com"]),
            patch.object(db, "claim_registration_batch_email", return_value=False),
            patch("core.email.provider.release_email") as release_email,
        ):
            with self.assertRaisesRegex(RuntimeError, "重复返回同一候选"):
                registration_service._prepare_registration_args(
                    "icloud_hide", batch_id="batch-a", job_id=2
                )

        release_email.assert_called_once_with(
            "same@example.com", status="available", note=ANY
        )

    def test_account_lookup_does_not_cross_match_duplicate_batch_email(self):
        job = {
            "id": 10,
            "batch_id": "batch-a",
            "email": "same@example.com",
            "account_id": None,
        }
        with (
            patch.object(db, "count_registration_jobs_by_batch_email", return_value=2),
            patch.object(db, "get_account_by_email") as lookup,
        ):
            account = registration_service._account_for_job(job)

        self.assertIsNone(account)
        lookup.assert_not_called()
