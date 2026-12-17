"""隔离库验证 Rust 交付检查点与停止收口，原生注册和外部请求使用替身。"""
from __future__ import annotations

import os
import tempfile
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from core.accounts.plans import service as plans
from core.kernels.rust import sentinel_rs
from core.kernels.rust.sentinel_rs import bridge
from core.operations.task_gateway import OperationLeaseLost
from core.registration import service as jobs
from core.storage import registration
from core.storage.accounts.credential_state import token_state
from tests.storage_support import record_fixtures, sentinel_rs_protocol_bridge_native as native
from tests.support_pg import PostgresTestCase

_CHILD = '''
import time
assert os.environ["SENTINEL_REGISTRATION_CHECKPOINTS"] == "1"
assert os.environ["SENTINEL_PLAN_CHECK_RECHECK_DELAY_MS"] == "0"
mode = os.environ["TEST_NATIVE_MODE"]
def checkpoint(kind, challenge):
    emit({"type":"checkpoint_prepare", "data":{"kind":kind,"challenge_id":challenge,"email":email}})
    ack = recv()
    assert ack["type"] == "checkpoint_ack" and ack["data"]["persisted"] is True
    assert ack["data"]["challenge_id"] == challenge
def progress(stage,state="running"):
    emit({"type":"progress","data":{"stage":stage,"state":state}})
def session(value):
    token = "different" if mode == "mismatch" else "header.payload.signature"
    emit({"type":"session","data":{"session":{"accessToken":token,"user":{"email":email}},
          "device_id":"fixture-device", "cookies":[{"name":"fixture","value":value,"domain":"chatgpt.com"}]}})
session("initial")
if mode == "snapshot_update":
    def snap(stage, vm_status):
        return {
            "capture_kind": "registration", "operation": "registration",
            "registration_driver": "sentinel_rs", "profile_driver": "sentinel_rs",
            "profile_source": "runtime", "generator_version": "native-fp-v1",
            "device_id": "fixture-device", "emulation": "Chrome149",
            "raw_payload": {"user_agent": "raw-UA", "stage": stage},
            "captured_fields": ["user_agent", "stage"],
            "http_observation": {"status": "partial", "requests": [{"host": "auth.openai.com", "method": "POST", "request_category": stage}]},
            "vm_observation": {"status": vm_status, "execution_status": vm_status},
            "captured_at": "2026-12-17T06:00:00Z", "observation_status": "observed",
        }
    with open(os.environ["SENTINEL_DEVICE_SNAPSHOT_PATH"], "w") as handle:
        json.dump(snap("password_create", "not_observed"), handle)
    emit({"type": "device_snapshot", "data": snap("password_create", "not_observed")})
    complete = snap("create_account", "collector_snapshot_executed")
    with open(os.environ["SENTINEL_DEVICE_SNAPSHOT_PATH"], "w") as handle:
        json.dump(complete, handle)
    emit({"type": "device_snapshot", "data": complete})
if mode == "killed_before_core":
    # 只终止当前离线替身。交付行已提交，父进程尚未收到核心检查点。
    import signal
    signal.raise_signal(signal.SIGKILL)
if mode in ("before", "lost"):
    progress("before")
    time.sleep(10)
checkpoint("core","core-1")
checkpoint("core","core-2")
progress("bootstrap")
emit({"type":"bootstrap","data":{"enabled":True,"ok":True}})
progress("bootstrap","success")
progress("plan_check")
if mode == "stopped":
    time.sleep(10)
if mode == "exit":
    raise SystemExit(8)
checkpoint("plan_slot","first")
if mode == "duplicate_slot":
    checkpoint("plan_slot","second")
initial = {"ok":True,"http_status":200,"accounts_json":{"accounts":{"default":{"account":{"plan_type":"free"}}}}}
emit({"type":"plan_check","data":{"enabled":True,"ok":True,"initial":initial,"recheck":None}})
progress("plan_check","success")
if mode == "after_plan":
    progress("twofa")
    time.sleep(10)
if mode == "failed_2fa":
    emit({"type":"twofa","data":{"enabled":True,"ok":False,"activate_attempts":1,
          "error_kind":"activate_unknown","http_status":200,"error":"PRIVATE",
          "error_detail":"Verification has expired."}})
    emit({"type":"progress","data":{"stage":"twofa","state":"failed","detail":"PRIVATE"}})
session("final")
'''


class CoreCheckpointTests(PostgresTestCase):
    email = "fixture@example.test"

    def setUp(self):
        registration.reset_ready()
        registration.init()
        self.attempt = registration.create_attempt(self.email)["id"]
        execution = "test-native-execution"
        run = registration.start_run(
            self.attempt, execution_id=execution, initial_status="running", action_type="registration",
        )
        folder = Path(tempfile.mkdtemp(prefix="turb-native-fixture-"))
        self.addCleanup(folder.rmdir)
        child = native.binary(folder)
        self.addCleanup(child.unlink)
        with child.open("a") as stream:
            stream.write(_CHILD)
        stack = ExitStack()
        self.addCleanup(stack.close)
        for key, value in {
            "attempt_id": self.attempt, "run_id": run["id"], "execution_id": execution,
            "step_instances": {}, "job_id": None,
        }.items():
            stack.enter_context(patch.object(jobs._THREAD_CTX, key, value, create=True))
        stack.enter_context(patch.object(bridge, "resolve_binary", return_value=child))
        stack.enter_context(patch("core.email.provider.validate_email_source", return_value="generic_api"))
        stack.enter_context(patch("core.email.provider.wait_for_otp", return_value="123456"))
        stack.enter_context(patch("core.email.provider.retain_email"))
        stack.enter_context(patch("config.proxy.PLAN_CHECK_REGISTRATION_RECHECK_DELAY", 0.0))
        stack.enter_context(patch("core.db.get_generic_api_email_by_email", return_value={"code_url": "http://mail.invalid/1"}))
        stack.enter_context(patch("core.db.update_account_codex_status"))
        stack.enter_context(patch("core.integrations.flow_trigger.trigger_flow", return_value={"status": "skipped"}))
        stack.enter_context(patch.object(plans, "TaskReporter"))
        from core.accounts.plans import registration_execution

        self.plan_task = stack.enter_context(patch.object(plans.account_task_store, "create_task", return_value=91))
        self.slot = stack.enter_context(patch.object(plans, "_wait_for_rate_slot"))
        self.plan_ref = stack.enter_context(patch.object(
            registration_execution, "capture_native_plan_reference", wraps=registration_execution.capture_native_plan_reference,
        ))
        self.core = stack.enter_context(patch.object(jobs, "persist_registration_core", wraps=jobs.persist_registration_core))
        self.cache = stack.enter_context(patch("core.storage.accounts.protocol_sessions.save_session", return_value=True))
        self.direct_query = stack.enter_context(patch.object(plans, "check_account_plan", side_effect=AssertionError))
        self.bootstrap_ids = []
        self.before_plan = []
        self.steps = set()
        self.twofa_failures = []
        self.plan_terminals = []

    def account(self):
        attempt = registration.get_attempt(self.attempt)
        return record_fixtures.snapshot_account(attempt["account_id"])

    def run_fixture(self, mode):
        def progress(stage, state="running", detail=None, **kwargs):
            self.steps.add(stage)
            if stage == "twofa" and state == "failed":
                self.twofa_failures.append(detail)
            if stage == "plan_check" and state in {"success", "failed", "skipped"}:
                self.plan_terminals.append(state)
            if stage == "bootstrap":
                self.bootstrap_ids.append(jobs._progress_step_instance(stage, state))
                self.before_plan.append(bool(self.account().get("access_token")))

        def cancel():
            if mode == "lost" and "before" in self.steps:
                raise OperationLeaseLost("模拟失租")
            target = {"stopped": "plan_check", "before": "before", "after_plan": "twofa"}.get(mode)
            if target in self.steps:
                raise jobs.StopRequested("模拟停止")

        with (
            patch.dict(os.environ, {"SENTINEL_PROTOCOL": "0", "TEST_NATIVE_MODE": mode}),
            patch.object(jobs, "report_job_progress", side_effect=progress),
            patch.object(jobs, "check_stop_requested", side_effect=cancel),
        ):
            return sentinel_rs.run_sentinel_rs_registration(
                self.email, "Sample", proxy="http://127.0.0.1:1", email_source="generic_api",
                registration_options={"twofa_enabled": mode == "failed_2fa", "codex_enabled": False,
                                      "plan_check_enabled": True, "bootstrap_enabled": True},
            )

    def test_stop_during_plan_keeps_core_written_before_bootstrap(self):
        with self.assertRaises(jobs.StopRequested):
            self.run_fixture("stopped")
        self.assertEqual([True, True], self.before_plan)
        self.assertEqual(1, len(set(self.bootstrap_ids)))
        self.assertEqual(1, self.core.call_count)
        self.assertTrue(self.account()["access_token"])
        self.assertEqual("postprocessing", registration.get_attempt(self.attempt)["checkpoint"])

    def test_stop_just_before_core_checkpoint_salvages_temporary_row(self):
        with self.assertRaises(jobs.StopRequested):
            self.run_fixture("before")
        self.assertEqual(1, self.core.call_count)
        self.assertTrue(self.account()["access_token"])
        self.assertEqual("initial", self.cache.call_args.args[2]["cookies"][0]["value"])

    def test_killed_child_leaves_committed_row_until_parent_cleanup(self):
        cleaned = []
        cleanup = sentinel_rs._cleanup_registration_workdir

        def observe_cleanup(folder, identity):
            cleaned.append((folder, (folder / "accounts.db").is_file()))
            cleanup(folder, identity)

        with patch.object(sentinel_rs, "_cleanup_registration_workdir", side_effect=observe_cleanup):
            result = self.run_fixture("killed_before_core")
        self.assertEqual(1, len(cleaned))
        folder, committed_file_present = cleaned[0]
        self.assertTrue(committed_file_present)
        self.assertFalse(folder.exists())
        self.assertTrue(result["partial_success"] and result["core_persisted"])
        self.core.assert_called_once()
        self.assertTrue(self.account()["access_token"])

    def test_lease_loss_never_salvages_the_stale_execution(self):
        with self.assertRaises(OperationLeaseLost):
            self.run_fixture("lost")
        self.core.assert_not_called()
        self.assertFalse(self.account().get("access_token"))

    def test_rejected_session_cannot_be_salvaged(self):
        result = self.run_fixture("mismatch")
        self.assertFalse(result["core_persisted"])
        self.core.assert_not_called()
        self.assertFalse(self.account().get("access_token"))

    def test_exit_after_core_is_partial_success_and_does_not_repeat_core(self):
        result = self.run_fixture("exit")
        self.assertTrue(result["partial_success"] and result["core_persisted"])
        self.assertEqual(1, self.core.call_count)
        self.assertTrue(self.account()["access_token"])

    def test_stop_after_plan_keeps_plan_and_single_observation(self):
        with self.assertRaises(jobs.StopRequested):
            self.run_fixture("after_plan")
        self.assertEqual("free", self.account()["current_plan_type"])
        self.slot.assert_not_called()
        self.assertEqual(1, self.plan_ref.call_count)
        self.assertEqual("has", token_state(self.account()))

    def test_duplicate_plan_slot_cannot_start_a_second_query(self):
        result = self.run_fixture("duplicate_slot")
        self.assertTrue(result["partial_success"] and result["core_persisted"])
        self.slot.assert_not_called()
        self.assertEqual(1, self.plan_ref.call_count)
        self.plan_task.assert_not_called()

    def test_success_writes_plan_once_and_refreshes_cookie_cache(self):
        result = self.run_fixture("ok")
        self.assertTrue(result["postprocess_success"])
        self.assertEqual(1, self.core.call_count)
        self.slot.assert_not_called()
        self.assertEqual(1, self.plan_ref.call_count)
        self.assertEqual(1, self.plan_task.call_count)
        self.direct_query.assert_not_called()
        self.assertEqual("final", self.cache.call_args.args[2]["cookies"][0]["value"])
        self.assertEqual("free", self.account()["current_plan_type"])
        self.assertEqual("has", token_state(self.account()))
        self.assertEqual(["success"], self.plan_terminals)

    def test_2fa_progress_and_final_result_show_only_verified_reason(self):
        result = self.run_fixture("failed_2fa")
        self.assertTrue(result["partial_success"] and result["core_persisted"])
        self.assertEqual("sentinel_rs_twofa_failed", result["cause_code"])
        reason = "2FA 未完成：MFA activate HTTP 200，缺少明确的激活成功回执，远端说明=Verification has expired."
        self.assertEqual(reason, result["error"])
        self.assertEqual([reason], self.twofa_failures)

    def test_plan_slot_timeout_hides_country_query_wording(self):
        from core.kernels.rust.sentinel_rs import registration_control

        orig_wait = registration_control._RegistrationWait
        with patch.object(
            registration_control,
            "_RegistrationWait",
            side_effect=lambda check_cancel, _deadline: orig_wait(check_cancel, 0.0),
        ):
            result = self.run_fixture("ok")
        self.slot.assert_not_called()
        self.plan_ref.assert_not_called()
        self.assertTrue(result["core_persisted"])
        self.assertNotIn("国家查询总期限已到", result.get("error") or "")

    def test_core_checkpoint_persists_latest_snapshot_before_ack(self):
        from cryptography.fernet import Fernet
        from core.storage.accounts import device_snapshots

        captured = []
        original = device_snapshots.save_captured_snapshot

        def inspect_save(account_id, email, snapshot, *, conn=None):
            captured.append(snapshot)
            return original(account_id, email, snapshot, conn=conn)

        key = Fernet.generate_key().decode("ascii")
        with (
            patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": key}),
            patch.object(device_snapshots, "save_captured_snapshot", side_effect=inspect_save),
        ):
            result = self.run_fixture("snapshot_update")
            stored = device_snapshots.load_registration_snapshot(self.account()["id"], self.email)
        self.assertTrue(result["postprocess_success"])
        self.assertEqual(1, len(captured))
        self.assertEqual("collector_snapshot_executed", captured[0]["vm_observation"]["execution_status"])
        self.assertIsNotNone(stored)
        self.assertEqual("collector_snapshot_executed", stored["vm_observation"]["execution_status"])
