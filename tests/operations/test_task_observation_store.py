"""统一步骤、事件与日志的存储回归。"""
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

from core import db, operation_task_store
from core.operations import run_log as task_run_log
from core.storage.operations import legacy_task_store
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture


class TaskObservationStoreTests(PostgresTestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        root = Path(self.directory.name)
        self.patches = [
            patch.object(task_run_log, "_LOG_ROOT", root),
            patch.object(task_run_log, "_TASK_LOG_ROOT", root / "tasks"),
            patch.object(legacy_task_store, "_SCHEMA", self.schema),
        ]
        for item in self.patches:
            item.start()
        legacy_task_store.init()
        operation_task_store.reset_ready()
        operation_task_store.init()

    def tearDown(self):
        fixture = getattr(self, "settlement_fixture", None)
        if fixture is not None:
            fixture.close()
        task_run_log.clear_current_context()
        for item in reversed(self.patches):
            item.stop()
        self.directory.cleanup()

    def test_native_event_and_log_share_identity_and_failure_location(self):
        task = operation_task_store.create_runtime_task(task_type="token_refresh", account_id=4001, email="native@example.test", trigger="test")
        task_id, run_id = int(task["id"]), int(task["run"]["id"])
        operation_task_store.append_runtime_event(run_id, stage="network", state="success", message="网络已就绪")
        failed = operation_task_store.append_runtime_event(run_id, stage="email_otp", state="failed", message="邮箱验证码等待超时")
        operation_task_store.finish_run(run_id, status="failed", error="邮箱验证码等待超时")

        logs = operation_task_store.read_task_run_log(task_id, run_id, cursor=0)["items"]
        line = next(item for item in logs if item.get("event_uuid") == failed["event_uuid"])
        self.assertEqual(failed["id"], line["event_id"])
        self.assertEqual("authenticate", line["main_step_id"])
        self.assertEqual(task_id, line["task_id"])
        self.assertEqual(run_id, line["run_id"])
        run = operation_task_store.get_run(run_id)
        self.assertEqual("complete", run["progress_stage"])
        self.assertEqual("email_otp", run["result_summary"]["failure_stage"])
        progress = operation_task_store.get_run_progress(task_id, run_id)
        self.assertEqual("email_otp", progress["failure"]["stage"])
        self.assertEqual(str(failed["id"]), str(progress["failure"]["event_id"]))
        self.assertEqual("explicit", progress["failure"]["evidence"])
        projected_task = operation_task_store.get_task(task_id)
        self.assertEqual("邮箱验证", projected_task["failure_stage_label"])
        listing = operation_task_store.list_tasks(task_id=str(task_id))
        self.assertTrue(all(item.get("label") for item in listing["facets"]["stage"]))

    def test_account_setup_observation_only_appends_correlated_event_and_log(self):
        from core.operations import runtime, task_gateway

        task = operation_task_store.create_runtime_task(
            task_type="account_setup", account_id=None, email="diagnostic@example.test", trigger="test",
        )
        task_id, run_id = task["id"], task["run"]["id"]
        execution = "诊断观察测试"
        claimed = operation_task_store.claim_run(run_id, execution_id=execution, worker_pid=os.getpid())
        context = task_gateway.OperationHandlerContext(claimed, execution_id=execution)
        context.report(stage="password", state="running", message="原阶段")
        run_before = operation_task_store.get_run(run_id)
        task_before = operation_task_store.get_task(task_id)
        progress_before = operation_task_store.get_run_progress(task_id, run_id)
        original_log_stage = task_run_log.current_context()
        proof = {"actions": [{"operation": "mfa_activate", "submission": "not_submitted"}]}
        with patch.object(context.cancellation, "checker") as cancellation_check, \
             patch.object(context, "remote_request_started") as remote_request, \
             patch.object(context, "finish") as finish, \
             runtime.operation_context(context.cancellation, reporter=context.report, observer=context.record_observation):
            checks_before = cancellation_check.call_count
            inserted = runtime.record_account_setup_observation(
                task_id=0, stage="twofa", message="检查已有激活状态", diagnostic=proof,
            )
            self.assertEqual(checks_before, cancellation_check.call_count)
            remote_request.assert_not_called()
            finish.assert_not_called()
        run_after = operation_task_store.get_run(run_id)
        task_after = operation_task_store.get_task(task_id)
        self.assertEqual(run_before["heartbeat_at"], run_after["heartbeat_at"])
        self.assertEqual(run_before["progress_stage"], run_after["progress_stage"])
        self.assertEqual(task_before["updated_at"], task_after["updated_at"])
        self.assertEqual(task_before["current_stage"], task_after["current_stage"])
        self.assertEqual(original_log_stage, task_run_log.current_context())
        self.assertEqual(progress_before, operation_task_store.get_run_progress(task_id, run_id))
        observation_event = next(
            row for row in operation_task_store.list_task_events(task_id, run_id=run_id)["items"]
            if row["event_type"] == "diagnostic.observation"
        )
        self.assertEqual(inserted["id"], observation_event["id"])
        self.assertEqual(proof, observation_event["detail"]["diagnostic"])
        self.assertEqual(run_before["run_uuid"], observation_event["detail"]["run_uuid"])
        self.assertEqual(execution, observation_event["detail"]["execution_id"])
        log = next(
            row for row in operation_task_store.read_task_run_log(task_id, run_id, cursor=0)["items"]
            if row.get("event_uuid") == observation_event["event_uuid"]
        )
        self.assertEqual(observation_event["id"], log["event_id"])
        self.assertEqual("diagnostic.observation", log["event_type"])
        self.assertEqual("twofa", log["stage"])

    def test_positive_legacy_id_links_observation_to_its_exact_projected_run(self):
        from core.operations import runtime

        legacy_id = legacy_task_store.create_task(
            task_type="account_setup", account_id=4006, email="legacy-setup@example.test", trigger="test",
        )
        legacy_task_store.start_task(legacy_id, message="开始设置")
        task = operation_task_store.find_task_by_source("account_action_tasks", str(legacy_id))
        run = operation_task_store.get_run(task["last_run_id"])
        before = legacy_task_store.get_task(legacy_id)
        inserted = runtime.record_account_setup_observation(
            task_id=legacy_id, stage="twofa", message="检查已有激活状态",
            diagnostic={"last_observed_stage": "twofa"},
        )
        self.assertEqual(task["id"], inserted["task_id"])
        self.assertEqual(run["id"], inserted["run_id"])
        self.assertEqual(run["run_uuid"], inserted["detail"]["run_uuid"])
        self.assertEqual(before, legacy_task_store.get_task(legacy_id))

        legacy_task_store.finish_task(
            legacy_id, status="failed", message="旧错误",
            diagnostic={"primary": {"reason_code": "internal.storage"}},
        )
        terminal = operation_task_store.get_run(run["id"])
        self.assertEqual(1, terminal["diagnostic_revision"])
        from core.storage.operations.observations import record_legacy_observation
        record_legacy_observation(
            legacy_id, stage="twofa", message="正式更正证据",
            diagnostic={"scope": {"run_id": str(run["id"])},
                        "primary": {"reason_code": "account.deactivated"}},
        )
        corrected = operation_task_store.get_run(run["id"])
        self.assertEqual(2, corrected["diagnostic_revision"])
        self.assertEqual("account.deactivated", corrected["diagnostic"]["primary"]["reason_code"])
        record_legacy_observation(
            legacy_id, stage="twofa", message="不属于该执行的证据",
            diagnostic={"scope": {"run_id": "999999999"},
                        "primary": {"reason_code": "internal.storage"}},
        )
        self.assertEqual(corrected["diagnostic"], operation_task_store.get_run(run["id"])["diagnostic"])
        from core.storage.operations.diagnostic_revisions import prepare_diagnostic_proposal_cur, apply_diagnostic_correction_cur
        with operation_task_store._connect() as conn, conn.cursor() as cur:
            manual = prepare_diagnostic_proposal_cur(
                cur, run_id=run["id"], observation={"origin": "correction", "primary": {"reason_code": "internal.storage"}},
                rule_id="verified_manual", reason="已核验人工诊断",
            )
            self.assertEqual("applied", apply_diagnostic_correction_cur(
                cur, proposal=manual, change_key="legacy-observation-manual",
            )["status"])
        saved_manual = operation_task_store.get_run(run["id"])
        record_legacy_observation(
            legacy_id, stage="twofa", message="相同正式观察重放",
            diagnostic={"scope": {"run_id": str(run["id"])}, "primary": {"reason_code": "account.deactivated"}},
        )
        self.assertEqual(saved_manual["diagnostic"], operation_task_store.get_run(run["id"])["diagnostic"])
        self.assertEqual(saved_manual["diagnostic_revision"], operation_task_store.get_run(run["id"])["diagnostic_revision"])
        legacy_task_store.finish_task(legacy_id, status="success", message="已确认成功", diagnostic={})
        final = operation_task_store.get_run(run["id"])
        self.assertEqual("success", final["diagnostic"]["basis"]["terminal_status"])
        self.assertIsNone(final["diagnostic"]["primary"])
        operation_task_store.sync_account_task(legacy_id)
        self.assertEqual(final["diagnostic_revision"], operation_task_store.get_run(run["id"])["diagnostic_revision"])

    def test_terminal_registration_progress_snapshot_is_cached_between_polls(self):
        """注册页 5 秒轮询不能反复重放终态 Run 的全部事件。"""
        from unittest.mock import patch
        from core.storage.operations import run_progress_reads, store as operation

        job = db.create_job("icloud_hide")
        db.update_job_progress(job["id"], "email_otp", "success", "验证码已确认")
        db.update_job(job["id"], status="success")
        db.finish_job_progress(job["id"], success=True)
        operation.clear_progress_snapshot_cache()
        with patch(
            "core.storage.operations.run_progress_reads.build_progress_snapshot",
            wraps=run_progress_reads.build_progress_snapshot,
        ) as build:
            first = operation.get_registration_progress([job["id"]])[job["id"]]
            second = operation.get_registration_progress([job["id"]])[job["id"]]
        self.assertEqual(1, build.call_count)
        self.assertEqual(first["progress"], second["progress"])

    def test_registration_transitions_survive_retry_and_share_log_uuid(self):
        job = db.create_job("icloud_hide", batch_id="observation-batch")
        for state in ("running", "failed", "running", "success"):
            db.update_job_progress(job["id"], "email_otp", state, "阶段转换")
        mapping = operation_task_store.get_registration_progress([job["id"]])[job["id"]]
        task_id, run_id = mapping["operation_task_id"], mapping["operation_run_id"]
        events = operation_task_store.list_task_events(task_id, run_id=run_id, after_id=0)["items"]
        transitions = [event for event in events if event["stage"] == "email_otp" and event["source_system"] == "registration_progress_events"]
        self.assertEqual(["stage.running", "stage.failed", "stage.running", "stage.success"], [event["event_type"] for event in transitions])
        self.assertEqual(4, len({event["event_uuid"] for event in transitions}))
        logs = operation_task_store.read_task_run_log(task_id, run_id, cursor=0)["items"]
        for event in transitions:
            line = next(item for item in logs if item.get("event_uuid") == event["event_uuid"])
            self.assertEqual(event["id"], line["event_id"])
        self.assertIsNone(mapping["progress"]["failure"])

    def test_later_registration_step_does_not_confirm_previous_running_step(self):
        job = db.create_job("icloud_hide")
        db.update_job_progress(job["id"], "email", "running", "准备邮箱")
        db.update_job_progress(job["id"], "browser", "running", "启动浏览器")
        self.assertEqual("running", db.get_job(job["id"])["progress_steps"]["email"]["state"])
        db.finish_job_progress(job["id"], success=True)
        step = db.get_job(job["id"])["progress_steps"]["email"]
        self.assertEqual("pending", step["state"])
        self.assertEqual("unconfirmed", step["evidence"])

    def test_registration_transition_history_survives_projection_failure(self):
        job = db.create_job("icloud_hide")
        from core.storage import db_legacy
        with patch.object(db_legacy, "_sync_operation_job"):
            for state in ("running", "failed", "running", "success"):
                db.update_job_progress(job["id"], "email_otp", state, "持久阶段证据")
        operation_task_store.sync_registration_job(job["id"])
        mapping = operation_task_store.get_registration_progress([job["id"]])[job["id"]]
        events = operation_task_store.list_task_events(mapping["operation_task_id"], run_id=mapping["operation_run_id"], after_id=0)["items"]
        transitions = [event for event in events if event["stage"] == "email_otp" and event["source_system"] == "registration_progress_events"]
        self.assertEqual(["stage.running", "stage.failed", "stage.running", "stage.success"], [event["event_type"] for event in transitions])

    def test_new_registration_stage_survives_template_extension(self):
        job = db.create_job("icloud_hide")
        db.update_job_progress(job["id"], "custom_driver_step", "running", "新增阶段")
        db.update_job_progress(job["id"], "custom_driver_step", "failed", "新增阶段失败")
        db.finish_job_progress(job["id"], success=False)
        progress = operation_task_store.get_registration_progress([job["id"]])[job["id"]]["progress"]
        self.assertEqual("custom_driver_step", progress["failure"]["stage"])
        self.assertTrue(any(step["id"] == "unknown:custom_driver_step" for step in progress["main_steps"]))

    def test_run_failure_does_not_overwrite_confirmed_stage_success(self):
        job = db.create_job("icloud_hide")
        db.update_job_progress(job["id"], "plan_check", "success", "查询成功")
        db.finish_job_progress(job["id"], success=False, detail="后续收口异常，位置待确认")
        self.assertEqual("success", db.get_job(job["id"])["progress_steps"]["plan_check"]["state"])

    def test_batch_distribution_uses_current_run_of_every_slot(self):
        from webui.route_helpers import _latest_progress_batch
        rows = [
            {"id": 1, "batch_id": "all-slots", "batch_index": 1, "status": "failed", "progress": {"failure": {"step_id": "authenticate", "label": "身份验证"}}},
            {"id": 2, "batch_id": "all-slots", "batch_index": 2, "status": "running", "progress": {"current": {"step_id": "network", "label": "分配网络"}}},
            {"id": 3, "batch_id": "all-slots", "batch_index": 3, "status": "failed", "progress": {"failure": {"step_id": "browser", "label": "启动浏览器"}}},
            {"id": 4, "root_job_id": 1, "retry_attempt": 1, "batch_id": "all-slots", "batch_index": 1, "status": "success", "progress": {"outcome": {"status": "success"}}},
        ]
        batch = _latest_progress_batch(rows)
        self.assertEqual(3, batch["total"])
        self.assertEqual([{"step_id": "network", "label": "分配网络", "count": 1}], batch["current_stage_counts"])
        self.assertEqual([{"step_id": "browser", "label": "启动浏览器", "count": 1}], batch["failure_stage_counts"])

    def test_public_gateway_captures_logger_once_with_current_stage(self):
        import logging
        from core.operations import concurrency, task_gateway
        from core.operations.executor import operation_log_context

        def handler(context):
            event = context.report(stage="network", state="success", message="阶段事件")
            with operation_log_context(context):
                logging.getLogger("task-observation-test").warning("普通日志已归属当前阶段")
            return task_gateway.OperationResult.success({"event_id": event["id"]})

        task_type = "test_observation_handler"
        aliases = patch.dict(concurrency._ALIASES)
        aliases.start()
        self.addCleanup(aliases.stop)
        concurrency.register_admission_alias(task_type, "maintenance_check")
        task_gateway.register_operation_handler(task_type, handler)
        fixture = install_native_settlement_fixture(self)
        try:
            created = operation_task_store.create_runtime_task(task_type=task_type, account_id=4999, email="gateway@example.test", trigger="test")
            task_id, run_id = created["id"], created["run"]["id"]
            result = task_gateway._execute_operation_handler(task_type, run_id)
            self.assertEqual("success", result["status"], result)
            fixture.wait_for_run_released(int(run_id))
            logs = operation_task_store.read_task_run_log(task_id, run_id, cursor=0)["items"]
            ordinary = [line for line in logs if line["message"] == "普通日志已归属当前阶段"]
            self.assertEqual(1, len(ordinary))
            self.assertEqual("network", ordinary[0]["stage"])
            self.assertEqual(task_id, ordinary[0]["task_id"])
            self.assertIsNotNone(ordinary[0].get("event_id"))
        finally:
            fixture.close()
            task_gateway.unregister_operation_handler(task_type)

    def test_legacy_event_log_correlation_uses_projected_identity(self):
        legacy_id = legacy_task_store.create_task(task_type="plan_check", account_id=4002, email="legacy@example.test", trigger="test")
        legacy_task_store.append_event(legacy_id, stage="plan_check", state="failed", message="查询套餐超时")
        task = operation_task_store.find_task_by_source("account_action_tasks", str(legacy_id))
        task_id, run_id = int(task["id"]), int(task["last_run_id"])
        event = next(event for event in operation_task_store.list_task_events(task_id, run_id=run_id)["items"] if event["event_type"] == "stage.failed")
        line = next(line for line in operation_task_store.read_task_run_log(task_id, run_id, cursor=0)["items"] if line.get("event_uuid") == event["event_uuid"])
        self.assertEqual(event["id"], line["event_id"])
        self.assertEqual("plan_check", line["main_step_id"])

    def test_legacy_lifecycle_events_keep_source_event_identity(self):
        legacy_id = legacy_task_store.create_task(task_type="live_check", account_id=4003, email="legacy-live@example.test", trigger="test")
        legacy_task_store.start_task(legacy_id, message="开始检查")
        legacy_task_store.finish_task(legacy_id, status="success", message="检查完成", result_summary={"ok": True})

        task = operation_task_store.find_task_by_source("account_action_tasks", str(legacy_id))
        task_id, run_id = int(task["id"]), int(task["last_run_id"])
        events = operation_task_store.list_task_events(task_id, run_id=run_id, after_id=0)["items"]
        lifecycle = [
            event for event in events
            if event["event_type"] in {"run.queued", "run.running", "run.success"}
        ]
        self.assertEqual(3, len(lifecycle))
        logs = operation_task_store.read_task_run_log(task_id, run_id, cursor=0)["items"]
        for event in lifecycle:
            self.assertEqual("account_action_events", event["source_system"])
            self.assertIsNotNone(event["source_event_id"])
            line = next(line for line in logs if line.get("event_uuid") == event["event_uuid"])
            self.assertEqual(event["id"], line["event_id"])
            self.assertEqual(event["source_event_id"], line["source_event_id"])
