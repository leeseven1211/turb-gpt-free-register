"""Roxy registration snapshots survive successful and partial account checkpoints."""
from contextlib import contextmanager
import copy
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from core.accounts import device_capture
from core.auth.browser.browser_submission import BrowserSubmissionReceipt
from core.browser.roxy.client import RoxyOpenResult
from core.registration import roxy
from tests.registration import test_registration_resume_session as resume_fixture


class RoxyRegistrationDeviceCaptureTests(unittest.TestCase):
    @contextmanager
    def capture_service(self, *, persist_error=None, build_error=None):
        built, saved = [], []
        real_build = device_capture.build_snapshot

        def build_snapshot(**kwargs):
            if build_error is not None:
                raise build_error
            built.append(copy.deepcopy(kwargs))
            return real_build(**kwargs)

        def persist(account_id, email, snapshot, **kwargs):
            if persist_error is not None:
                raise persist_error
            saved.append((account_id, email, copy.deepcopy(snapshot)))
            return {"ok": True}

        with (
            patch.object(device_capture, "build_snapshot", side_effect=build_snapshot),
            patch.object(device_capture, "kernel_build_manifest", return_value={
                "kernel": "browser_roxy", "source_sha256": "fixture-build",
            }),
            patch.object(device_capture, "persist_captured_snapshot", side_effect=persist),
        ):
            yield built, saved

    def opened(self):
        return RoxyOpenResult(
            profile_id="fixture-profile",
            raw={"data": {"debuggerAddress": "private-connection"}},
            device_capture={
                "profile_id": "fixture-profile",
                "request_input": {"os": "macOS"},
                "api_returned": {"create": {"data": {"os": "Windows"}}},
            },
        )

    def test_saved_account_checkpoint_retains_same_registration_snapshot(self):
        opened = self.opened()
        with (
            self.capture_service() as (built, saved),
            patch("core.db.insert_account", return_value=29),
            patch.object(roxy.RoxyBrowserClient, "mark_profile_bound"),
        ):
            first = roxy._save_roxy_account_checkpoint(
                email="fixture@example.test", access_token="private-at",
                session_info={"user": {"email": "fixture@example.test"}}, opened=opened,
                openai_password=None, proxy=None, email_source="icloud_hide",
            )
            opened.raw["data"]["userAgent"] = "later-value"
            second = roxy._save_roxy_account_checkpoint(
                email="fixture@example.test", access_token="private-at",
                session_info={"user": {"email": "fixture@example.test"}}, opened=opened,
                openai_password=None, proxy=None, email_source="icloud_hide",
            )
        self.assertEqual((first, second), (29, 29))
        self.assertEqual(len(saved), 2)
        self.assertEqual(len(built), 1)
        self.assertEqual(saved[0], saved[1])
        self.assertEqual(saved[0][:2], (29, "fixture@example.test"))
        snapshot = saved[0][2]
        self.assertEqual(snapshot["raw_payload"], {
            "profile_id": "fixture-profile",
            "request_input": {"os": "macOS"},
            "api_returned": {"create": {"data": {"os": "Windows"}}},
        })
        self.assertEqual(snapshot["http_observation"], {"status": "not_observed"})
        self.assertEqual(snapshot["vm_observation"], {"status": "not_observed"})
        self.assertEqual(snapshot["observation_status"], "partial")
        self.assertEqual(snapshot["capture_kind"], "operation")
        self.assertEqual(snapshot["operation"], "registration_login")
        self.assertEqual(snapshot["registration_driver"], "")
        for private in ("private-at", "private-connection", "later-value"):
            self.assertNotIn(private, json.dumps(snapshot))

    def test_pending_email_checkpoint_saves_snapshot_after_account_creation(self):
        with (
            self.capture_service() as (_, saved),
            patch("core.registration.checkpoints.save_email_verification_checkpoint", return_value=31),
            patch.object(roxy.RoxyBrowserClient, "mark_profile_bound"),
        ):
            result = roxy._save_pending_email_verification_checkpoint(
                email="fixture@example.test", openai_password="private-password",
                opened=self.opened(), proxy=None,
            )
        self.assertEqual(result, 31)
        self.assertEqual([row[:2] for row in saved], [(31, "fixture@example.test")])
        self.assertEqual(saved[0][2]["capture_kind"], "operation")
        self.assertEqual(saved[0][2]["registration_driver"], "")
        self.assertNotIn("private-password", json.dumps(saved))

    def test_successful_core_save_also_persists_device_snapshot(self):
        fixture = resume_fixture.ResumeSessionFlowTests()
        with fixture.run_context() as (_, mocks), self.capture_service() as (built, saved):
            result = fixture.run_registration()
        self.assertTrue(result["success"], result.get("error"))
        self.assertEqual([row[:2] for row in saved], [(19, "resume@example.test")])
        self.assertEqual(len(built), 1)
        self.assertEqual(saved[0][2]["raw_payload"]["profile_id"], "unit-profile")
        self.assertEqual(saved[0][2]["capture_kind"], "operation")
        self.assertEqual(saved[0][2]["operation"], "registration_resume")
        self.assertEqual(saved[0][2]["registration_driver"], "")

    def accepted_profile_receipt(self):
        return BrowserSubmissionReceipt(
            kind="profile", stage="profile", endpoint_kind="profile_submit",
            http_method="POST", http_status=200, phase="confirmed", result="success",
        )

    def successful_auth(self, *, remote_identity, add_receipt=True):
        def authenticate(driver, *, state, **_kwargs):
            state.access_token = "private-at"
            state.remote_identity = remote_identity
            state.create_acknowledged = True
            if add_receipt:
                driver._browser_submission_receipts = [self.accepted_profile_receipt()]
            return SimpleNamespace(
                session_info={"accessToken": "private-at", "user": {"email": "resume@example.test"}},
                lightweight_post_auth=False, token_budget=roxy.StageBudget.start(120),
            )
        return authenticate

    def test_signup_resolved_as_existing_is_only_an_operation_even_with_accepted_receipt(self):
        fixture = resume_fixture.ResumeSessionFlowTests()
        with (
            fixture.run_context(action="registration") as (_, _mocks),
            self.capture_service() as (_, saved),
            patch.object(roxy, "_run_roxy_authentication",
                         side_effect=self.successful_auth(remote_identity="existing")),
        ):
            result = fixture.run_registration(existing_password=None)
        self.assertTrue(result["success"], result.get("error"))
        self.assertEqual(saved[0][2]["capture_kind"], "operation")
        self.assertEqual(saved[0][2]["operation"], "registration_login")
        self.assertEqual(saved[0][2]["registration_driver"], "")

    def authentication_creates_password_then_reconciles(self, *, initial_identity):
        def execute(driver, request, state, *, callbacks, **_kwargs):
            state.remote_identity = initial_identity
            state.openai_password = "private-created-password"
            driver._browser_submission_receipts = [BrowserSubmissionReceipt(
                kind="password", stage="password_create", endpoint_kind="password_submit",
                http_method="POST", http_status=200, phase="confirmed", result="success",
            )]
            state.account_id = callbacks.save_pending_checkpoint(
                email=request.email, openai_password=state.openai_password,
            )
            state.remote_identity = "existing"
            state.access_token = "private-at"
            return SimpleNamespace(
                session_info={"accessToken": "private-at", "user": {"email": request.email}},
                lightweight_post_auth=False, token_budget=roxy.StageBudget.start(120),
            )
        return execute

    def test_created_here_fact_survives_later_existing_login(self):
        fixture = resume_fixture.ResumeSessionFlowTests()
        with (
            fixture.run_context(action="registration") as (_, _mocks),
            self.capture_service() as (_, saved),
            patch("core.kernels.browser.roxy.registration.runner.execute_registration_auth",
                  side_effect=self.authentication_creates_password_then_reconciles(
                      initial_identity="new_candidate")),
        ):
            result = fixture.run_registration(existing_password=None)
        self.assertTrue(result["success"], result.get("error"))
        self.assertEqual(result["remote_identity"], "existing")
        self.assertEqual(saved[0][2]["capture_kind"], "registration")
        self.assertEqual(saved[0][2]["registration_driver"], "roxy")

    def test_initial_existing_identity_does_not_gain_created_here_fact(self):
        fixture = resume_fixture.ResumeSessionFlowTests()
        with (
            fixture.run_context(action="registration") as (_, _mocks),
            self.capture_service() as (_, saved),
            patch("core.kernels.browser.roxy.registration.runner.execute_registration_auth",
                  side_effect=self.authentication_creates_password_then_reconciles(
                      initial_identity="existing")),
        ):
            result = fixture.run_registration(existing_password=None)
        self.assertTrue(result["success"], result.get("error"))
        self.assertEqual(saved[0][2]["capture_kind"], "operation")
        self.assertEqual(saved[0][2]["registration_driver"], "")

    def test_only_new_identity_with_this_run_accepted_submission_is_registration(self):
        fixture = resume_fixture.ResumeSessionFlowTests()
        with (
            fixture.run_context(action="registration") as (_, _mocks),
            self.capture_service() as (_, saved),
            patch.object(roxy, "_run_roxy_authentication",
                         side_effect=self.successful_auth(remote_identity="new_candidate")),
        ):
            result = fixture.run_registration(existing_password=None)
        self.assertTrue(result["success"], result.get("error"))
        self.assertEqual(saved[0][2]["capture_kind"], "registration")
        self.assertEqual(saved[0][2]["registration_driver"], "roxy")

    def test_old_submission_receipt_cannot_promote_signup_into_registration(self):
        fixture = resume_fixture.ResumeSessionFlowTests()
        with (
            fixture.run_context(action="registration") as (driver, _mocks),
            self.capture_service() as (_, saved),
            patch.object(roxy, "_run_roxy_authentication",
                         side_effect=self.successful_auth(remote_identity="new_candidate", add_receipt=False)),
        ):
            driver._browser_submission_receipts = [self.accepted_profile_receipt()]
            result = fixture.run_registration(existing_password=None)
        self.assertTrue(result["success"], result.get("error"))
        self.assertEqual(saved[0][2]["capture_kind"], "operation")
        self.assertEqual(saved[0][2]["registration_driver"], "")

    def test_resume_action_cannot_create_registration_snapshot_without_saved_password(self):
        fixture = resume_fixture.ResumeSessionFlowTests()
        with (
            fixture.run_context(action="registration_resume") as (_, _mocks),
            self.capture_service() as (_, saved),
            patch.object(roxy, "_run_roxy_authentication",
                         side_effect=self.successful_auth(remote_identity="new_candidate")),
        ):
            result = fixture.run_registration(existing_password=None)
        self.assertTrue(result["success"], result.get("error"))
        self.assertEqual(saved[0][2]["capture_kind"], "operation")
        self.assertEqual(saved[0][2]["operation"], "registration_resume")
        self.assertEqual(saved[0][2]["registration_driver"], "")

    def test_failed_new_account_keeps_accepted_creation_evidence_after_checkpoint(self):
        fixture = resume_fixture.ResumeSessionFlowTests()

        def fail_after_creation(driver, *, state, **_kwargs):
            state.account_id = 31
            state.remote_identity = "new_candidate"
            state.create_acknowledged = True
            driver._browser_submission_receipts = [self.accepted_profile_receipt()]
            raise TimeoutError("session unavailable after accepted creation")

        with (
            fixture.run_context(action="registration") as (_, _mocks),
            self.capture_service() as (_, saved),
            patch.object(roxy, "_run_roxy_authentication", side_effect=fail_after_creation),
        ):
            result = fixture.run_registration(existing_password=None)
        self.assertFalse(result["success"])
        self.assertEqual(result["account_id"], 31)
        self.assertEqual([row[:2] for row in saved], [(31, "resume@example.test")])
        self.assertEqual(saved[0][2]["capture_kind"], "registration")

    def test_failed_resume_keeps_only_operation_evidence_after_checkpoint(self):
        fixture = resume_fixture.ResumeSessionFlowTests()

        def fail_after_checkpoint(driver, *, state, **_kwargs):
            state.account_id = 31
            state.remote_identity = "new_candidate"
            driver._browser_submission_receipts = [self.accepted_profile_receipt()]
            raise TimeoutError("resume unavailable")

        with (
            fixture.run_context(action="registration_resume") as (_, _mocks),
            self.capture_service() as (_, saved),
            patch.object(roxy, "_run_roxy_authentication", side_effect=fail_after_checkpoint),
        ):
            result = fixture.run_registration()
        self.assertFalse(result["success"])
        self.assertEqual([row[:2] for row in saved], [(31, "resume@example.test")])
        self.assertEqual(saved[0][2]["capture_kind"], "operation")
        self.assertEqual(saved[0][2]["operation"], "registration_resume")

    def test_capture_errors_do_not_change_checkpoint_result_or_log_private_details(self):
        private = "private-password private-response private-connection"
        for error_stage in ("build", "persist"):
            with (
                self.capture_service(
                    build_error=RuntimeError(private) if error_stage == "build" else None,
                    persist_error=RuntimeError(private) if error_stage == "persist" else None,
                ),
                patch("core.registration.checkpoints.save_email_verification_checkpoint", return_value=31),
                patch.object(roxy.RoxyBrowserClient, "mark_profile_bound"),
                self.assertLogs(roxy.logger, level="WARNING") as logged,
            ):
                result = roxy._save_pending_email_verification_checkpoint(
                    email="fixture@example.test", openai_password="private-password",
                    opened=self.opened(), proxy=None,
                )
            self.assertEqual(result, 31)
            self.assertIn("RuntimeError", "\n".join(logged.output))
            self.assertNotIn(private, "\n".join(logged.output))
