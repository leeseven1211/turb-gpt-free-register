"""终态旧控制字段与规范诊断独立的行为对照。"""
from collections import Counter
from contextlib import nullcontext
from copy import deepcopy
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pytest

from core.integrations.c2a.monitor import _settle_target
from core.operations import progress, task_gateway
from core.registration.service import _build_retry_info
from core.storage.operations import bulk_retry_reconcile, runtime
from tests.support_pg import PostgresTestCase


class _TerminalRead:
    def __init__(self, events):
        self.events = events
        self.rows = []

    def execute(self, query, params):
        if "SELECT * FROM" in query:
            pytest.fail("终态收口查询了整段事件历史")
        assert "operation_events" in query
        stages = params[-1] if "effective_route" in query else params[1]
        latest = {}
        for event in reversed(self.events):
            if event["stage"] in stages:
                checkpoint = event["event_type"] in {"stage.success", "stage.failed"} if "DISTINCT ON (stage," in query else True
                latest.setdefault((event["stage"], checkpoint), event)
        self.rows = list(latest.values())

    def fetchone(self):
        return next(iter(self.rows), None)

    def fetchall(self):
        return self.rows


class _FinishCursor(_TerminalRead):
    def __init__(self):
        super().__init__([_event("login_password", "failed")])
        self.run = {"id": 2, "task_id": 3, "status": "running", "task_type": "token_refresh",
                    "progress_stage": "login_password", "parent_task_id": 4,
                    "data": {"remote_intent": {"kind": "remote_write", "action": "token_refresh", "receipt_state": "unknown"},
                             "remote_receipt": {"receipt_state": "unknown", "detail": {"response_observed": False}}}}
        self.actions = None

    def cursor(self):
        return nullcontext(self)

    def execute(self, query, params):
        if "FOR UPDATE OF r" in query:
            self.rows = [self.run]
        elif "operation_events" in query and "SELECT" in query:
            super().execute(query, params)
        elif "operation_runs" in query and "RETURNING" in query:
            status, _, _, _, category, code, message, summary, context, _ = params
            self.run.update(status=status, result_summary=json.loads(summary), error_category=category,
                            error_code=code, error_message=message,
                            data={**self.run["data"], **json.loads(context)})
            self.rows = [self.run]
        elif "operation_tasks" in query:
            self.actions = json.loads(params[5])
        elif "INSERT INTO" in query and "operation_events" in query:
            self.rows = [{"id": 5}]
        else:
            assert "operation_resources" in query


def _event(stage, state, event_id=1):
    return {"id": event_id, "run_id": 2, "stage": stage,
            "event_type": f"stage.{state}", "detail": {"step_state": state}}


def test_finish_run_uses_saved_context_without_page_projection():
    def finish(diagnostic):
        cursor = _FinishCursor()
        parent_states = []

        def reconcile(cur, parent_id, *, child_task_id):
            parent_states.append(bulk_retry_reconcile._ordinary_state([cur.run]))

        with (
            patch.object(progress, "build_progress_snapshot", side_effect=AssertionError("终态调用页面步骤图")),
            patch.object(runtime, "build_progress_snapshot", side_effect=AssertionError("终态调用页面步骤图"), create=True),
            patch.object(runtime, "_reconcile_parent_task_cur", side_effect=reconcile),
            patch("core.storage.operations.diagnostics.write_terminal_diagnostic_cur",
                  side_effect=lambda cur, *, run, observation, legacy: {**run, "diagnostic": observation}),
        ):
            result = runtime.finish_run(2, status="failed", error="密码页显示明确错误", _settlement_conn=cursor,
                                        result_summary={"cause_code": "password_change_required"}, diagnostic=diagnostic)
        return result, cursor.actions, parent_states[0]

    baseline, actions, parent = finish(None)
    diagnosed, actions_with_diagnostic, parent_with_diagnostic = finish({"reason_code": "fixture.other_reason"})
    assert actions_with_diagnostic == actions == [{"action": "retry", "label": "重新执行"}]
    assert diagnosed["status"] == baseline["status"] == "failed"
    assert diagnosed["result_summary"] == baseline["result_summary"]
    assert diagnosed["result_summary"]["outcome"] == "request_unknown"
    assert diagnosed["result_summary"]["cause_code"] == "password_change_required"
    assert diagnosed["error_code"] == baseline["error_code"] == "password_change_required"
    assert diagnosed["data"]["remote_receipt"] == baseline["data"]["remote_receipt"]
    assert parent_with_diagnostic == parent
    assert parent["status"] == "attention_required"
    assert parent["actions"][0]["action"] == "reconcile"


def test_ordinary_retry_calls_are_unchanged_after_diagnostic():
    controls = {"id": 3, "status": "attention_required", "result_summary": {"outcome": "request_unknown"}}

    def retry(task):
        business_calls = []
        with (
            patch("core.bulk_operations.execution.retry_managed", return_value=None),
            patch.object(task_gateway._operation(), "retry_runtime_task",
                         side_effect=lambda task_id, **kwargs: business_calls.append((task_id, kwargs)) or {"id": 7}),
            patch.object(task_gateway, "notify_dispatch", side_effect=lambda: business_calls.append("dispatch")),
        ):
            return task_gateway.default_operation_retry(task), business_calls

    retry_info, business_calls = retry(controls)
    assert retry({**controls, "diagnostic": {"reason_code": "fixture.remote_pending"}}) == (retry_info, business_calls)
    assert retry_info["accepted"] is True
    assert business_calls == [(3, {"trigger": "manual_retry", "data": {"retry_action": "manual_retry"}}), "dispatch"]


@pytest.mark.parametrize(("task_type", "status", "error", "summary", "stage", "events", "expected"), [
    ("email_change", "attention_required", "邮箱换绑结果待核验",
     {"outcome": "request_unknown", "reconcile_required": True, "cause_code": "email_change_submit_unconfirmed"},
     "email_change", [], ("workflow", "email_change_receipt_missing", "email_change", None, "inferred")),
    ("token_refresh", "failed", "密码页显示明确错误",
     {"outcome": "request_unknown", "cause_code": "password_change_required"},
     "login_password", [_event("login_password", "failed")],
     ("external", "password_change_required", "login_password", "1", "explicit")),
    ("registration_resume", "failed",
     "registration_failed: RuntimeError: 无法切换到创建密码页：create_account_password_navigation_timeout",
     {"cause_code": "registration_failed"}, "password", [_event("password", "failed")],
     ("workflow", "password_entry_navigation_timeout", "password", "1", "explicit")),
    ("codex_retry", "failed", "temporary failure", {"outcome": "failed"}, "queued", [],
     ("internal", "codex_retry_failure_diagnostics_missing", None, None, None)),
    ("codex_retry", "failed", "temporary failure", {}, "network", [_event("network", "success")],
     ("internal", "network_failure_diagnostics_missing", "network", "1", "inferred")),
    ("codex_retry", "failed", "未找到 Node 可执行文件，请确认已安装 Node.js 并加入 PATH，当前路径不可用",
     {}, "network", [_event("network", "success")], ("configuration", "configuration.missing", "login", None, "inferred")),
    ("plan_check", "failed", "自动刷新 AT 失败：未收到登录验证码邮件",
     {"auto_refresh_at": {"attempted": True, "ok": False, "status": "failed",
                          "cause_code": "email_otp_no_mail", "error": "未收到登录验证码邮件"}},
     "plan_check", [_event("plan_check", "failed", 2)], ("external", "email_otp_no_mail", "login_password", "2", "explicit")),
    ("extract_link", "failed", "平台提链失败",
     {"failure_stage": "payment", "mode": "extract_only", "extraction_status": "failed", "payment_status": "not_started"},
     "payment", [_event("payment", "skipped")], ("external", "extract_provider_failed", "extraction", None, "inferred")),
    ("token_refresh", "success", "", {}, "token", [_event("authenticate", "failed"), _event("token", "success", 2)],
     (None, None, "authenticate", "1", "explicit")),
    ("codex_retry", "failed", "temporary failure", {}, "network",
     [_event("network", "failed"), _event("network", "running", 2)],
     ("internal", "network_failure_diagnostics_missing", "network", "1", "explicit")),
    ("codex_retry", "failed", "temporary failure", {}, "network",
     [_event("network", "failed"), _event("network", "success", 2)],
     ("internal", "network_failure_diagnostics_missing", "network", "2", "inferred")),
    ("codex_retry", "failed", "temporary failure", {}, "complete",
     [_event("network", "success"), _event("complete", "running", 2)],
     ("internal", "network_failure_diagnostics_missing", "network", "1", "inferred")),
    ("codex_retry", "failed", "temporary failure", {}, "network",
     [_event("login_password", "failed"), _event("login_password", "skipped", 2), _event("network", "success", 3)],
     ("internal", "login_password_failure_diagnostics_missing", "login_password", "1", "explicit")),
    ("account_completion", "failed", "temporary failure",
     {"child_tasks": [{"task_id": 9, "status": "failed", "task_type": "token_refresh",
                       "failure_stage": "login_password", "failure_event_id": "77"}]}, "complete", [],
     ("internal", "login_password_failure_diagnostics_missing", "login_password", "77", "inferred")),
])
def test_legacy_terminal_codes_match_pre_change_samples(task_type, status, error, summary, stage, events, expected):
    from core.storage.operations.terminal_errors import legacy_terminal_error_fields, read_legacy_stage_context

    run = {"id": 2, "progress_stage": stage,
           "progress_steps": {event["stage"]: event["detail"]["step_state"] for event in events}}
    stage_context = read_legacy_stage_context(_TerminalRead(events), run, summary)
    (category, code, raw), patch_fields = legacy_terminal_error_fields(error, task_type, status, summary, stage_context)
    assert (category, code, patch_fields.get("failure_stage"), patch_fields.get("failure_event_id"),
            patch_fields.get("failure_evidence")) == expected
    assert raw == (error or None)


@pytest.mark.parametrize("error", ["remail_order_request_unknown", "registration_identity_verification_required", "invalid_auth_step"])
def test_registration_retry_still_uses_fixed_error_text(error):
    from core.storage.operations.terminal_errors import legacy_terminal_error_fields

    summary = {"cause_code": "registration_failed"}
    controls = {"id": 2, "status": "failed", "error_message": error}
    (_, _, stored_error), _ = legacy_terminal_error_fields(error, "registration_resume", "failed", summary, {})
    baseline = _build_retry_info(controls, account=None, successful_retry=None)
    with_diagnostic = _build_retry_info({**controls, "error_message": stored_error,
                                        "diagnostic": {"reason_code": "registration.local.failure"}},
                                       account=None, successful_retry=None)
    assert not baseline["retryable"]
    assert with_diagnostic == baseline


def test_c2a_monitor_still_consumes_legacy_run_code_fallback():
    from core.storage.operations.terminal_errors import legacy_terminal_error_fields

    (_, code, _), _ = legacy_terminal_error_fields("C2A 回传异常", "c2a_session_reimport", "failed", {}, {})
    run = {"id": 2, "account_id": 3, "email_snapshot": "test@example.test", "status": "failed",
           "backend": "fixture", "remote_id": "remote", "monitor_managed": True, "result_summary": {}}

    def settle(fields):
        row = {"account_id": 3, "email": "test@example.test"}
        target = {"task_id": 4, "state": "pending", "key": "原回传任务"}
        counts = {"reasons": Counter()}
        active = _settle_target("fixture", row, "remote", target, {4: {**run, **fields}}, counts, 100)
        return row, target, counts, active

    baseline = settle({"error_code": "task_failure_diagnostics_missing"})
    with_diagnostic = settle({"error_code": code,
                              "diagnostic": {"reason_code": "c2a_remote_account_missing"}})
    assert with_diagnostic == baseline
    assert with_diagnostic[1]["state"] == "pending"
    assert settle({"error_code": "c2a_remote_account_missing"})[1]["state"] == "done"


def _mixed_children(child_id):
    return {
        "child_tasks": [child_id, {"task_id": 11, "status": "failed",
                                  "failure_stage": "network", "failure_event_id": "22"}],
        "child_result": {"task_id": 10, "status": "failed",
                         "failure_stage": "login_password", "failure_event_id": "21"},
    }


@pytest.mark.parametrize("child_id", [10, "10"])
def test_scalar_child_reference_keeps_public_reason_order(child_id):
    from core.bulk_operations.results import project_one
    from core.storage.operations.bulk_common import public_target_result
    from core.storage.operations.terminal_errors import legacy_terminal_error_fields

    summary = _mixed_children(child_id)
    original = deepcopy(summary)
    (_, code, error), context = legacy_terminal_error_fields("temporary failure", "account_completion", "failed", summary, {})
    run = {"status": "failed", "result_summary": {**summary, **context}, "error_code": code, "error_message": error}
    projection = project_one({"run": run}, operation_key="account_completion")
    result = public_target_result(projection, summary=run["result_summary"], message=error, error_code=code)
    assert result["reason"]["code"] == "login_password_failure_diagnostics_missing"
    assert run["result_summary"]["failure_event_id"] == "21"
    assert summary == original


class TerminalCompatibilityStoreTests(PostgresTestCase):
    def setUp(self):
        from core import account_task_store, operation_task_store
        from core.operations import run_log

        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        log_root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", log_root))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", log_root / "tasks"))
        self.store = operation_task_store
        self.store.reset_ready()
        self.store.init()

    def test_terminal_reason_freezes_same_bulk_retry_members(self):
        from core.bulk_operations.results import project_one
        from core.storage import records
        from core.storage.operations import bulk, bulk_common

        cases = {
            "selected_route": (2, [("login_password", "failed", {}), ("network", "success", {"route_attempt_no": 2})], "network"),
            "event_route": (None, [("login_password", "failed", {"route_attempt_no": 1}),
                                   ("network", "success", {"route_attempt_no": 2})], "network"),
            "old_execution": (None, [("login_password", "failed", {"execution_id": "earlier"}),
                                      ("network", "success", {"execution_id": "current"})], "login_password"),
            "skipped": (None, [("login_password", "failed", {}), ("login_password", "skipped", {}),
                               ("network", "success", {})], "login_password"),
            "stopped": (None, [("login_password", "failed", {}), ("login_password", "stopped", {}),
                               ("network", "success", {})], "login_password"),
            "pending": (None, [("login_password", "failed", {}), ("login_password", "pending", {}),
                               ("network", "success", {})], "login_password"),
            "child_summary": (None, [], "login_password"),
            "mixed_child_summary": (None, [], "login_password"),
        }
        ids = self.seed(records.ACCOUNTS, [{"email": f"{case}@example.test"} for case in cases])
        case_by_account = dict(zip(ids, cases, strict=True))
        with patch("core.bulk_operations.catalog.capture_settings",
                   return_value={"config_revision": "test-v1", "effective_settings": {}}):
            selection = bulk.create_selection(request_key="source", source={"kind": "ids", "ids": ids},
                                              operation_key="codex_retry", parameters={}, config_revision="test-v1")
            bulk.freeze_selection(selection["id"])
            batch = bulk.create_batch(request_key="batch", selection_id=selection["id"], selection_revision=1,
                                      operation_key="codex_retry", parameters={}, config_revision="test-v1", max_concurrency=16)
        def submit(conn, targets, context):
            return [
                {"target_round_id": target["id"], "disposition": "created", "task_id": created["id"],
                 "run_id": created["run"]["id"], "step_key": "codex_retry", "relation": "owned_root"}
                for target in targets
                for created in [self.store.create_runtime_task(
                    task_type="codex_retry", account_id=target["account_id"],
                    email=f"{case_by_account[target['account_id']]}@example.test", trigger="test",
                    batch_id=context["batch_id"], conn=conn,
                )]
            ]

        bulk.process_batch(batch["id"], submit)
        targets = bulk.list_targets(batch["id"])["items"]
        self.assertEqual(len(cases), len(targets))
        expected = {"network": set(), "login_password": set()}
        expected_round_targets = {"network": set(), "login_password": set()}
        actual = {}
        for target in targets:
            case = case_by_account[int(target["account_id"])]
            selected_route, events, stage = cases[case]
            run_id = target["run_id"]
            observation = None
            self.assertIsNotNone(self.store.claim_run(run_id, execution_id="current", worker_pid=123))
            if selected_route:
                with bulk_common.connect() as conn, conn.cursor() as cur:
                    cur.execute(f"UPDATE {bulk_common.table('operation_runs')} SET data=data || %s::jsonb WHERE id=%s",
                                (json.dumps({"selected_route_attempt_no": selected_route}), run_id))
            for raw_stage, state, detail in events:
                if state == "stopped":
                    # 原生上报只接受当前阶段状态枚举。回填旧格式，复现旧阶段行。
                    event = self.store.append_runtime_event(run_id, stage=raw_stage, state="skipped", detail=detail, message=raw_stage)
                    with bulk_common.connect() as conn, conn.cursor() as cur:
                        cur.execute(f"UPDATE {bulk_common.table('operation_events')} SET event_type='stage.stopped', "
                                    "detail=jsonb_set(detail,'{step_state}',%s::jsonb) WHERE id=%s", (json.dumps(state), event["id"]))
                        cur.execute(f"UPDATE {bulk_common.table('operation_runs')} "
                                    "SET progress_steps=jsonb_set(progress_steps,%s,%s::jsonb) WHERE id=%s",
                                    ([raw_stage], json.dumps(state), run_id))
                else:
                    event = self.store.append_runtime_event(run_id, stage=raw_stage, state=state, detail=detail, message=raw_stage)
                    if case == "old_execution" and state == "failed":
                        ref = {"kind": "event", "event_id": str(event["id"]), "event_uuid": event["event_uuid"]}
                        observation = {"primary": {"reason_code": "internal.storage",
                            "location": {"stage": raw_stage, "evidence_ref": ref},
                            "evidence": {"source": "failure_event", "refs": [ref]}}}
            summary = {}
            if case == "child_summary":
                summary["child_result"] = {"task_id": 99, "status": "failed", "task_type": "token_refresh",
                                           "failure_stage": "login_password", "failure_event_id": "77"}
            elif case == "mixed_child_summary":
                summary = _mixed_children(10)
            run = self.store.finish_run(run_id, status="failed", error="temporary failure", execution_id="current",
                                        result_summary=summary, diagnostic=observation)
            if observation is not None:
                event_id = observation["primary"]["location"]["evidence_ref"]["event_id"]
                self.assertEqual(event_id, run["result_summary"]["failure_event_id"])
                self.assertNotEqual("internal.storage", run["diagnostic"]["primary"]["reason_code"])
                self.assertFalse(run["diagnostic"]["basis"]["evidence_tokens"], event_id)
            projected = project_one({"run": run}, operation_key="codex_retry")
            public = bulk_common.public_target_result(projected, summary=run["result_summary"],
                                                      message=run["error_message"], error_code=run["error_code"])
            actual[case] = public["reason"]["code"]
            expected[stage].add((int(target["account_id"]), int(target["id"])))
            expected_round_targets[stage].add(int(target["target_round_id"]))
        self.assertEqual({case: f"{stage}_failure_diagnostics_missing" for case, (_, _, stage) in cases.items()}, actual)

        bulk.project_pending()
        for stage, members in expected.items():
            reason = f"{stage}_failure_diagnostics_missing"
            with bulk_common.connect() as conn, conn.cursor() as cur:
                self.assertEqual(expected_round_targets[stage], set(bulk_common.public_reason_target_ids(cur, batch["id"], [reason])))
            retry = bulk.create_round(batch["id"], request_key=f"retry-{stage}",
                                      source={"view": "round", "round_id": batch["round_id"]},
                                      selection={"kind": "result_filter", "states": ["failed"],
                                                 "reason_codes": [reason]})
            frozen = bulk.freeze_round(retry["id"])
            with bulk_common.connect() as conn, conn.cursor() as cur:
                cur.execute(f"SELECT target_id,canonical_target_id FROM {bulk_common.table('operation_selection_targets')} "
                            "WHERE selection_id=%s", (frozen["member_selection_id"],))
                selected = cur.fetchall()
            self.assertEqual(members, {(int(target["target_id"]), int(target["canonical_target_id"])) for target in selected})

    def test_successful_network_event_remains_legacy_only(self):
        task = self.store.create_runtime_task(task_type="codex_retry", account_id=None,
                                              email="test@example.test", trigger="test")
        run_id = task["run"]["id"]
        self.store.claim_run(run_id, execution_id="test-run", worker_pid=123)
        event = self.store.append_runtime_event(run_id, stage="network", state="success", message="已领取线路")
        ref = {"kind": "event", "event_id": str(event["id"]), "event_uuid": event["event_uuid"]}
        row = self.store.finish_run(run_id, status="failed", error="temporary failure", execution_id="test-run",
                                    diagnostic={"primary": {"reason_code": "internal.storage",
                                        "location": {"stage": "network", "evidence_ref": ref},
                                        "evidence": {"source": "failure_event", "refs": [ref]}}})
        self.assertEqual(row["result_summary"]["failure_event_id"], str(event["id"]))
        self.assertEqual(row["result_summary"]["failure_evidence"], "inferred")
        self.assertEqual(row["error_code"], "network_failure_diagnostics_missing")
        diagnostic = row["diagnostic"]
        self.assertNotEqual(diagnostic["primary"]["reason_code"], "internal.storage")
        self.assertFalse(diagnostic["primary"].get("location"))
        self.assertEqual(diagnostic["basis"]["evidence_tokens"], [])
