"""既有 Run 进度事件、时间和线程关联用例。"""

from unittest.mock import patch
from core import db
from core.registration import service as registration_service


class JobProgressEventCases:
    def _project_job_progress(self, job_id):
        from core import account_task_store
        from core.storage.operations import store as operation

        with patch.object(account_task_store, "_SCHEMA", self.schema), patch.object(account_task_store, "_READY_KEY", ""):
            operation.sync_registration_job(job_id)
            return operation.get_registration_progress([job_id])[job_id]["progress"]

    def test_closeout_events_have_own_time_and_preserve_running_history(self):
        from core.storage.operations import store as operation

        start, update, end = (f"2026-10-13T09:24:{second}+00:00" for second in ("23", "28", "53"))
        for success, failure_state in ((True, "failed"), (False, "failed"), (False, "stopped")):
            with self.subTest(success=success, failure_state=failure_state):
                job = db.create_job("icloud_hide")
                with patch.object(db, "_registration_now", return_value=start):
                    db.update_job_progress(job["id"], "profile", "pending")
                    db.update_job_progress(job["id"], "complete", "running")
                    db.update_job_progress(job["id"], "email_otp", "running", step_instance_id="otp-a")
                with patch.object(db, "_registration_now", return_value=update):
                    db.update_job_progress(job["id"], "email_otp", "running", step_instance_id="otp-a")
                with patch.object(db, "_registration_now", return_value=end):
                    db.finish_job_progress(job["id"], success=success, failure_state=failure_state)
                steps = db.get_job(job["id"])["progress_steps"]
                self.assertEqual(end, steps["email_otp"]["occurred_at"])
                self.assertEqual(start, steps["email_otp"]["started_at"])
                self.assertEqual([start, update], [item["occurred_at"] for item in steps["email_otp"]["transitions"]])
                self.assertEqual("pending" if success else failure_state, steps["email_otp"]["state"])
                self.assertEqual(None if success else end, steps["email_otp"].get("completed_at"))
                for stage in ("profile", "complete"):
                    self.assertEqual(end, steps[stage]["occurred_at"])
                self.assertNotIn("started_at", steps["profile"])
                self.assertNotIn("completed_at", steps["profile"])
                progress = self._project_job_progress(job["id"])
                events = operation.list_task_events(progress["task_id"], run_id=progress["run_id"])["items"]
                self.assertEqual([start, update, end], [item["created_at"] for item in events if item["raw_stage"] == "email_otp"])

    def test_closeout_preserves_explicit_terminal_time_and_refreshes_complete_time(self):
        start, terminal, end, repeat = (f"2026-10-13T09:24:{second}+00:00" for second in ("20", "23", "28", "53"))
        for terminal_state in ("success", "failed", "stopped", "skipped"):
            with self.subTest(terminal_state=terminal_state):
                job = db.create_job("icloud_hide")
                with patch.object(db, "_registration_now", return_value=start):
                    db.update_job_progress(job["id"], "email_otp", "running")
                with patch.object(db, "_registration_now", return_value=terminal):
                    db.update_job_progress(job["id"], "email_otp", terminal_state)
                before = db.get_job(job["id"])["progress_steps"]["email_otp"]
                with patch.object(db, "_registration_now", return_value=end):
                    db.finish_job_progress(job["id"], success=False)
                after = db.get_job(job["id"])["progress_steps"]["email_otp"]
                self.assertEqual(before, after)
                self.assertEqual(end, db.get_job(job["id"])["progress_steps"]["complete"]["occurred_at"])
                with patch.object(db, "_registration_now", return_value=repeat):
                    db.finish_job_progress(job["id"], success=False)
                self.assertEqual(repeat, db.get_job(job["id"])["progress_steps"]["complete"]["occurred_at"])

    def test_recovery_event_uses_recovery_time_without_changing_running_history(self):
        start, end = "2026-10-13T09:24:23+00:00", "2026-10-13T09:25:03+00:00"
        job = db.create_job("icloud_hide")
        db.update_job(job["id"], status="running")
        with patch.object(db, "_registration_now", return_value=start):
            db.update_job_progress(job["id"], "email_otp", "running", step_instance_id="otp-a")
        with patch.object(db, "_registration_now", return_value=end):
            self.assertEqual(1, db.recover_interrupted_registration_jobs())
        step = db.get_job(job["id"])["progress_steps"]["email_otp"]
        self.assertEqual(start, step["started_at"])
        self.assertEqual(start, step["transitions"][0]["occurred_at"])
        self.assertEqual(end, step["completed_at"])
        self.assertEqual(end, step["occurred_at"])
        progress = self._project_job_progress(job["id"])
        auth = next(item for item in progress["main_steps"] if item["id"] == "authenticate")
        self.assertEqual([start, end], [item["created_at"] for item in auth["attempts"]])

    def test_legacy_sync_keeps_independent_row_time_and_marks_synthetic_time_unknown(self):
        from core.storage.operations import store as operation

        start, actual = "2026-10-13T09:24:23+00:00", "2026-10-13T09:24:53+00:00"
        job = db.create_job("icloud_hide")
        db._patch_job(job["id"], {"progress_steps": {"submit_email": {
            "state": "running", "started_at": start, "transition_id": "legacy-event",
            "route_attempt_no": 1,
        }}})
        progress = self._project_job_progress(job["id"])
        auth = next(item for item in progress["main_steps"] if item["id"] == "authenticate")
        self.assertIsNone(auth["attempts"][0]["created_at"])
        self.assertFalse(auth["attempts"][0]["event_time_known"])
        with operation._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {operation._table('operation_events')} SET created_at=%s WHERE event_uuid=%s", (actual, "legacy-event"))
        progress = self._project_job_progress(job["id"])
        auth = next(item for item in progress["main_steps"] if item["id"] == "authenticate")
        self.assertEqual(actual, auth["attempts"][0]["created_at"])
        self.assertTrue(auth["attempts"][0]["event_time_known"])

    def test_repeated_running_events_keep_own_time_and_original_stage_start(self):
        from core import account_task_store
        from core.storage.operations import store as operation

        with patch.object(account_task_store, "_SCHEMA", self.schema), patch.object(account_task_store, "_READY_KEY", ""):
            account_task_store.init()
        job = db.create_job("icloud_hide", batch_id="stage-event-time")
        stamps = ["2026-10-13T09:24:23+00:00", "2026-10-13T09:24:28+00:00", "2026-10-13T09:24:53+00:00"]
        for stamp, message in zip(stamps, ["等待输入框", "邮箱已填写", "等待认证跳转"]):
            with patch.object(db, "_registration_now", return_value=stamp):
                db.update_job_progress(job["id"], "submit_email", "running", message, step_instance_id="email-instance")
        step = db.get_job(job["id"])["progress_steps"]["submit_email"]
        self.assertEqual(stamps[0], step["started_at"])
        self.assertEqual(stamps, [item["occurred_at"] for item in step["transitions"]])
        operation.sync_registration_job(job["id"])
        progress = operation.get_registration_progress([job["id"]])[job["id"]]["progress"]
        auth = next(item for item in progress["main_steps"] if item["id"] == "authenticate")
        attempts = [item for item in auth["attempts"] if item["raw_stage"] == "submit_email"]
        self.assertEqual(stamps, [item["created_at"] for item in attempts])
        self.assertEqual(stamps[0], auth["started_at"])
        self.assertEqual("running", auth["state"])

    def test_automatic_route_retry_resets_stage_timestamps_and_keeps_history(self):
        job = db.create_job("icloud_hide", batch_id="route-batch")
        with patch.object(db, "_registration_now", side_effect=[
            "2026-08-28T11:11:40", "2026-08-28T11:12:17", "2026-08-28T11:12:40",
            "2026-08-28T11:16:18", "2026-08-28T11:16:19", "2026-08-28T11:16:27",
            "2026-08-28T11:16:38", "2026-08-28T11:16:48",
        ]):
            db.update_job_progress(job["id"], "email", "running")
            db.update_job_progress(job["id"], "browser", "running")
            db.update_job_progress(job["id"], "browser", "success")
            db.begin_job_route_attempt(
                job["id"], retry_kind="proxy_rotation", retry_reason="login shell",
            )
            db.update_job_progress(job["id"], "email", "running")
            db.update_job_progress(job["id"], "email", "success")
            db.update_job_progress(job["id"], "browser", "running")
            db.update_job_progress(job["id"], "browser", "success")

        row = db.get_job(job["id"])
        self.assertEqual(row["internal_retry_count"], 1)
        self.assertEqual(row["route_attempt_no"], 2)
        self.assertEqual(row["progress_steps"]["browser"]["started_at"], "2026-08-28T11:16:38")
        self.assertEqual(row["progress_steps"]["browser"]["completed_at"], "2026-08-28T11:16:48")
        self.assertEqual(row["route_attempts"][0]["progress_steps"]["browser"]["started_at"], "2026-08-28T11:12:17")
        self.assertEqual(row["route_attempts"][0]["progress_steps"]["browser"]["completed_at"], "2026-08-28T11:12:40")

    def test_late_callback_with_old_route_context_does_not_mutate_current_steps(self):
        job = db.create_job("icloud_hide", batch_id="late-route")
        db.update_job_progress(job["id"], "email", "running")
        db.begin_job_route_attempt(job["id"], retry_kind="proxy_rotation")
        db.update_job_progress(
            job["id"], "browser", "failed", "旧线路回调",
            route_attempt_no=1, step_instance_id="old-instance", operation_run_id=11,
        )
        row = db.get_job(job["id"])
        self.assertEqual(2, row["route_attempt_no"])
        self.assertEqual({}, row["progress_steps"])

    def test_late_running_same_step_instance_only_appends_audit_transition(self):
        job = db.create_job("icloud_hide", batch_id="late-instance")
        db.update_job_progress(
            job["id"], "network", "running", "申请线路",
            route_attempt_no=1, step_instance_id="network-instance", operation_run_id=7,
        )
        db.update_job_progress(
            job["id"], "network", "success", "线路已就绪",
            route_attempt_no=1, step_instance_id="network-instance", operation_run_id=7,
        )
        before = db.get_job(job["id"])["progress_steps"]["network"]
        db.update_job_progress(
            job["id"], "network", "running", "迟到线路回调",
            route_attempt_no=1, step_instance_id="network-instance", operation_run_id=7,
        )
        after = db.get_job(job["id"])["progress_steps"]["network"]
        self.assertEqual("success", after["state"])
        self.assertEqual(before["started_at"], after["started_at"])
        self.assertEqual(before["completed_at"], after["completed_at"])
        self.assertEqual(3, len(after["transitions"]))
        self.assertEqual(3, len({item["transition_id"] for item in after["transitions"]}))
        self.assertTrue(all(item["step_instance_id"] == "network-instance" for item in after["transitions"]))

    def test_service_progress_callback_reuses_stage_instance_and_rotates_with_route(self):
        from core.registration import service as registration_service

        job = db.create_job("icloud_hide", batch_id="service-route-context")
        registration_service._THREAD_CTX.job_id = int(job["id"])
        registration_service._THREAD_CTX.run_id = 77
        registration_service._THREAD_CTX.operation_run_id = 88
        registration_service._THREAD_CTX.execution_id = "service-test"
        try:
            registration_service._bind_progress_route_context(1)
            registration_service._persist_job_progress(job["id"], "network", "running", "申请线路")
            registration_service._persist_job_progress(job["id"], "network", "success", "线路已就绪")
            first = db.get_job(job["id"])["progress_steps"]["network"]
            first_instance = first["step_instance_id"]
            self.assertEqual(first_instance, first["transitions"][0]["step_instance_id"])
            self.assertEqual(first_instance, first["transitions"][1]["step_instance_id"])

            db.begin_job_route_attempt(job["id"], retry_kind="service_test_route")
            registration_service._bind_progress_route_context(2)
            registration_service._persist_job_progress(job["id"], "network", "running", "换线申请")
            second = db.get_job(job["id"])["progress_steps"]["network"]
            self.assertNotEqual(first_instance, second["step_instance_id"])
            self.assertEqual(2, second["route_attempt_no"])
        finally:
            for attr in ("job_id", "run_id", "operation_run_id", "execution_id", "route_attempt_no", "step_instances", "progress_context"):
                try:
                    delattr(registration_service._THREAD_CTX, attr)
                except AttributeError:
                    pass

    def test_service_callback_snapshot_survives_worker_thread_handoff(self):
        import threading
        from core.registration import service as registration_service

        job = db.create_job("icloud_hide", batch_id="async-route-context")
        registration_service._THREAD_CTX.job_id = int(job["id"])
        registration_service._THREAD_CTX.operation_run_id = 88
        try:
            registration_service._bind_progress_route_context(1)
            registration_service._persist_job_progress(job["id"], "network", "running", "申请线路")
            instance_id = db.get_job(job["id"])["progress_steps"]["network"]["step_instance_id"]

            callback = lambda: registration_service._persist_job_progress(
                job["id"], "network", "running", "异步回调",
                route_attempt_no=1, operation_run_id=88, step_instance_id=instance_id,
            )
            worker = threading.Thread(target=callback)
            worker.start()
            worker.join(timeout=5)
            self.assertFalse(worker.is_alive())
            transitions = db.get_job(job["id"])["progress_steps"]["network"]["transitions"]
            self.assertEqual(2, len(transitions))
            self.assertEqual(instance_id, transitions[-1]["step_instance_id"])
        finally:
            for attr in ("job_id", "operation_run_id", "route_attempt_no", "step_instances", "progress_context"):
                try:
                    delattr(registration_service._THREAD_CTX, attr)
                except AttributeError:
                    pass

    def test_otp_evidence_is_redacted_and_classified(self):
        job = db.create_job("icloud_hide")
        db.record_job_otp_evidence(
            job["id"], request_kind="initial", ui_ack="confirmed", detail="验证码页已打开",
        )
        db.record_job_otp_evidence(
            job["id"], request_kind="resend", ui_ack="unconfirmed", detail="点击重发",
        )
        db.record_job_otp_evidence(
            job["id"], detail="验证码邮件未到达", failure_code="otp_delivery_missing",
        )

        row = db.get_job(job["id"])
        self.assertEqual(row["otp_request_count"], 2)
        self.assertEqual(row["otp_failure_code"], "otp_delivery_missing")
        self.assertEqual(len(row["otp_evidence"]), 3)
