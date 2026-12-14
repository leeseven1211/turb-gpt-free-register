"""终态诊断保持原批量重试成员与历史事件语义。"""
from core.storage.operations.bulk_selection_freeze import freeze_account_selection
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import operations_diagnostic_compatibility as fixture


from tests.operations.diagnostic_legacy_contract_cases import _mixed_children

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
        ids = record_fixtures.seed_accounts( [{"email": f"{case}@example.test"} for case in cases])
        case_by_account = dict(zip(ids, cases, strict=True))
        with patch("core.bulk_operations.catalog.capture_settings",
                   return_value={"config_revision": "test-v1", "effective_settings": {}}):
            selection = bulk.create_selection(request_key="source", source={"kind": "ids", "ids": ids},
                                              operation_key="codex_retry", parameters={}, config_revision="test-v1")
            freeze_account_selection(selection["id"])
            batch = bulk.create_batch(request_key="batch", selection_id=selection["id"], selection_revision=1,
                                      operation_key="codex_retry", parameters={}, config_revision="test-v1", max_concurrency=16)
        bulk.process_batch(batch["id"], fixture.codex_target_submitter(case_by_account))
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
                fixture.select_route_attempt(run_id, selected_route)
            for raw_stage, state, detail in events:
                if state == "stopped":
                    # 原生上报只接受当前阶段状态枚举。回填旧格式，复现旧阶段行。
                    event = self.store.append_runtime_event(run_id, stage=raw_stage, state="skipped", detail=detail, message=raw_stage)
                    fixture.backfill_stopped_event(event["id"], run_id, raw_stage, state)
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
            self.assertEqual(expected_round_targets[stage], fixture.saved_reason_target_ids(batch["id"], reason))
            retry = bulk.create_round(batch["id"], request_key=f"retry-{stage}",
                                      source={"view": "round", "round_id": batch["round_id"]},
                                      selection={"kind": "result_filter", "states": ["failed"],
                                                 "reason_codes": [reason]})
            frozen = bulk.freeze_round(retry["id"])
            selected = fixture.frozen_retry_members(frozen["member_selection_id"])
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
