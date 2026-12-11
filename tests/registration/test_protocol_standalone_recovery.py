"""独立注册只恢复确认退出的原执行。"""

import errno
import socket
from unittest.mock import patch

from core.registration import service
from core.registration.standalone import run_protocol_in_context
from core.storage import registration
from core.storage.registration import standalone as registration_standalone
from tests.registration.support_protocol_standalone import ProtocolStandaloneCase


class ProtocolStandaloneRecoveryTests(ProtocolStandaloneCase):
    def _start_old_cli_run(self, *, state="started", host=None, pid=812345, data=None):
        attempt = registration_standalone.prepare_attempt(self.email)
        run = registration.start_run(
            attempt["id"], execution_id="old-cli", worker_pid=pid, initial_status="running",
            data=data if data is not None else {"entrypoint": "protocol_cli", "worker_host": host or socket.gethostname()},
        )
        if state:
            registration.save_password_checkpoint(
                attempt["id"], email=self.email, password="fixture-original-password", state=state,
                run_id=run["id"], execution_id="old-cli",
            )
        return attempt, run

    def test_dead_local_cli_run_recovers_only_same_attempt_and_reuses_password(self):
        attempt, run = self._start_old_cli_run()
        other = registration_standalone.prepare_attempt("other-" + self.email)
        other_run = registration.start_run(other["id"], execution_id="other-cli", worker_pid=912345, initial_status="running",
            data={"entrypoint": "protocol_cli", "worker_host": socket.gethostname()})
        def resume(**kwargs):
            self.assertEqual(kwargs["existing_password"], "fixture-original-password")
            self.assertEqual(service.registration_fact_context()["attempt_id"], attempt["id"])
            return {"registration_success": False, "request_unknown": True}
        with patch.object(registration_standalone.os, "kill", side_effect=ProcessLookupError(errno.ESRCH, "旧进程已退出")) as probe, patch.object(registration, "recover_interrupted_runs") as global_recovery:
            run_protocol_in_context(resume, {"email": self.email})
        probe.assert_called_once_with(812345, 0)
        global_recovery.assert_not_called()
        self.assertEqual(registration.get_run(run["id"])["status"], "request_unknown")
        self.assertEqual(registration.get_run(other_run["id"])["status"], "running")
        self.assertEqual(registration.get_attempt(attempt["id"])["target_status"], "request_unknown")
        self.assertEqual(len(registration.list_runs(attempt["id"])), 2)

    def test_dead_prepared_run_stays_interrupted_and_does_not_claim_submission(self):
        attempt, run = self._start_old_cli_run(state="prepared")
        with patch.object(registration_standalone.os, "kill", side_effect=ProcessLookupError(errno.ESRCH, "已退出")):
            registration_standalone.prepare_attempt(self.email)
        self.assertEqual(registration.get_run(run["id"])["status"], "interrupted")
        self.assertEqual(registration.get_attempt(attempt["id"])["remote_account_state"], "not_started")

    def test_live_pid_or_permission_denied_does_not_allow_takeover(self):
        _, run = self._start_old_cli_run()
        self.legacy_release_fixture.expect_active_run_conflict(run)
        for error in (None, PermissionError(errno.EPERM, "无法确认 PID")):
            with self.subTest(error=type(error).__name__), patch.object(registration_standalone.os, "kill", side_effect=error), self.assertRaisesRegex(RuntimeError, "活动执行"):
                run_protocol_in_context(lambda **kwargs: self.fail("不应抢占驱动"), {"email": self.email})
        self.assertEqual(registration.get_run(run["id"])["status"], "running")

    def test_foreign_host_or_legacy_owner_is_never_recovered_by_local_pid(self):
        _, run = self._start_old_cli_run(host="foreign-worker-host")
        self.legacy_release_fixture.expect_active_run_conflict(run)
        with patch.object(registration_standalone.os, "kill") as probe, self.assertRaisesRegex(RuntimeError, "活动执行"):
            run_protocol_in_context(lambda **kwargs: self.fail("不应抢占驱动"), {"email": self.email})
        probe.assert_not_called()
        self.assertEqual(registration.get_run(run["id"])["status"], "running")

    def test_dead_cli_with_saved_core_closes_run_and_never_repeats_driver(self):
        attempt, run = self._start_old_cli_run()
        registration.persist_core_account(
            attempt["id"], access_token="fixture-access-token", account={"email": self.email},
            run_id=run["id"], execution_id="old-cli",
        )
        with patch.object(registration_standalone.os, "kill", side_effect=ProcessLookupError(errno.ESRCH, "已退出")), self.assertRaisesRegex(RuntimeError, "核心账号已保存"):
            run_protocol_in_context(lambda **kwargs: self.fail("已有核心账号不能再次注册"), {"email": self.email})
        self.assertEqual(registration.get_run(run["id"])["status"], "partial_success")
        self.assertTrue(registration.get_run(run["id"])["result_summary"]["registration_success"])
        self.assertEqual(len(registration.list_runs(attempt["id"])), 1)
        self.assertEqual(registration.get_attempt(attempt["id"])["local_account_state"], "persisted")
