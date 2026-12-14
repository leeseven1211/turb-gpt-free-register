from __future__ import annotations
import json
from core.storage.accounts import password_recovery as store
from tests.storage_support import account_record_fixtures
from tests.storage_support import password_setup_service_passwordsetupservicetests_cases3_scenario

"""协议补密码的真实私有检查点、执行围栏及服务编排。"""





class PasswordSetupServiceTestsCases3:
    def test_existing_totp_secret_is_passed_to_password_reauthentication(self):
        account_record_fixtures.update_account(self.account_id, {"totp_secret": "fixture-totp-secret"})
        def add(_session, _email, _password, **kwargs):
            self.assertEqual(kwargs["totp_secret"], "fixture-totp-secret")
            kwargs["on_dispatched"]()
            kwargs["on_confirmed"]()
        result = self.run_service(add)
        self.assertTrue(result["ok"])
        self.assertNotIn("fixture-totp-secret", json.dumps(result))

    def test_unknown_dispatch_keeps_same_candidate_after_execution_restart(self):
        candidates = []
        def unknown(session, email, password, **kwargs):
            candidates.append(password)
            kwargs["on_dispatched"]()
            raise self.service.ProtocolPasswordSetupError("password_setup_transport", "请求无回执", request_unknown=True)
        first = self.run_service(unknown)
        self.assertEqual("unknown", first["remote_receipt_state"])
        self.assertNotIn("account_password", self.extra())
        self.assertEqual("unknown", store.resume_password_recovery(**self.owner).state)
        self.end_owner()
        self.owner = self.make_owner()
        def confirmed(session, email, password, **kwargs):
            candidates.append(password)
            kwargs["on_dispatched"]()
            kwargs["on_confirmed"]()
            return {"ok": True}
        self.assertTrue(self.run_service(confirmed)["ok"])
        self.assertEqual(candidates[0], candidates[1])
        self.assertEqual(candidates[0], self.extra()["account_password"])

    def test_explicit_remote_rejection_keeps_candidate_and_refreshed_token(self):
        def rejected(session, email, password, **kwargs):
            kwargs["on_dispatched"]()
            raise self.service.ProtocolPasswordSetupError("password_setup_already_set", "远端已有密码")
        result = self.run_service(rejected)
        self.assertFalse(result["ok"])
        self.assertEqual("rejected", result["remote_receipt_state"])
        self.assertNotIn("account_password", self.extra())
        self.assertEqual("fresh-token", account_record_fixtures.snapshot_account(self.account_id)["access_token"])

    def test_existing_local_password_still_checks_remote_and_can_be_added(self):
        for state in (None, "candidate", "confirmed"):
            with self.subTest(state=state):
                extra = {"account_password": "Already-set-1"}
                if state:
                    extra["account_password_state"] = state
                account_record_fixtures.update_account(self.account_id, {"extra_json": json.dumps(extra)})

                def add(session, email, password, **kwargs):
                    self.assertEqual("Already-set-1", self.extra()["account_password"])
                    kwargs["on_dispatched"]()
                    kwargs["on_confirmed"]()

                result = self.run_service(add)
                self.assertEqual("success", result["status"])
                self.assertNotEqual("Already-set-1", self.extra()["account_password"])
                self.assertEqual("confirmed", self.extra()["account_password_state"])

    def test_remote_rejection_preserves_existing_local_candidate(self):
        account_record_fixtures.update_account(self.account_id, {
            "extra_json": json.dumps({"account_password": "Candidate-only", "account_password_state": "candidate"})})

        def rejected(session, email, password, **kwargs):
            kwargs["on_dispatched"]()
            raise self.service.ProtocolPasswordSetupError("password_setup_already_set", "远端已有密码")

        result = self.run_service(rejected)
        self.assertEqual("password_setup_already_set", result["error_code"])
        self.assertEqual("Candidate-only", self.extra()["account_password"])
        self.assertEqual("candidate", self.extra()["account_password_state"])

    def test_lost_execution_cannot_submit_or_confirm_password(self):
        def stale(session, email, password, **kwargs):
            password_setup_service_passwordsetupservicetests_cases3_scenario.stale_database_1(self.owner)
            kwargs["on_dispatched"]()
            self.fail("失去执行身份应在提交前阻断")
        result = self.run_service(stale)
        self.assertFalse(result["ok"])
        self.assertFalse(result["mutation_submitted"])
        self.assertNotIn("account_password", self.extra())

    def test_cancellation_from_callback_survives_auth_adapter(self):
        from core.operations.runtime import OperationCancelled
        def cancelled(session, email, password, **kwargs):
            raise OperationCancelled("stop")
        with self.assertRaises(OperationCancelled):
            self.run_service(cancelled)

    def test_auth_failure_does_not_dispatch_and_raw_error_is_not_returned(self):
        def forbidden(*args, **kwargs):
            self.fail("登录失败不可补密码")
        result = self.run_service(forbidden, login=lambda *a, **k: {"ok": False, "error": "raw-cookie=SECRET"})
        self.assertFalse(result["ok"])
        self.assertFalse(result["mutation_submitted"])
        self.assertNotIn("SECRET", json.dumps(result))

    def test_auth_deactivation_is_preserved_without_submitting_password(self):
        def forbidden(*args, **kwargs):
            self.fail("已停用账号不可补密码")
        result = self.run_service(forbidden, login=lambda *a, **k: {
            "ok": False, "status": "deactivated", "error": "account_deactivated",
        })
        self.assertEqual("deactivated", result["status"])
        self.assertEqual("account_deactivated", result["error_code"])
        self.assertFalse(result["mutation_submitted"])

    def test_confirmed_password_closes_authentication_and_password_progress(self):
        from core.operations.progress import build_progress_snapshot
        events = []
        def confirmed(session, email, password, **kwargs):
            kwargs["on_dispatched"]()
            kwargs["on_confirmed"]()
            return {"ok": True}
        result = self.run_service(confirmed, report=lambda **event: events.append(event))
        persisted = [{**event, "id": index, "event_type": "stage." + event["state"]}
                     for index, event in enumerate(events, 1)]
        progress = build_progress_snapshot(1, 2, "password_setup", {
            "status": "success", "data": {"config_snapshot": {"password_driver": "protocol"}},
            "result_summary": result,
        }, persisted)
        states = {step["id"]: step["state"] for step in progress["main_steps"]}
        self.assertEqual("success", states["authenticate"])
        self.assertEqual("success", states["set_password"])

    def test_rejected_password_closes_failed_progress_without_hiding_authenticated_success(self):
        events = []
        def rejected(session, email, password, **kwargs):
            kwargs["on_dispatched"]()
            raise self.service.ProtocolPasswordSetupError("password_setup_already_set", "远端已有密码")
        self.run_service(rejected, report=lambda **event: events.append(event))
        terminal = [(event["stage"], event["state"]) for event in events if event["state"] != "running"]
        self.assertEqual([("login", "success"), ("set_password", "failed")], terminal)

    def test_cancellation_after_confirmation_keeps_success_receipt_and_stops_followup(self):
        from core.operations.runtime import OperationCancelled
        def confirmed(session, email, password, **kwargs):
            kwargs["on_dispatched"]()
            kwargs["on_confirmed"]()
            raise OperationCancelled("确认后取消")
        result = self.run_service(confirmed)
        self.assertTrue(result["ok"])
        self.assertTrue(result["stop_requested"])
        self.assertEqual("confirmed", result["remote_receipt_state"])
        self.assertTrue(self.extra()["account_password"])
