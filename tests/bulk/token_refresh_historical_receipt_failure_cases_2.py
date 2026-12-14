"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
import uuid
from core.storage.operations import bulk, store
from tests.storage_support import token_refresh_scenario
from tests.storage_support import token_refresh_facts as facts


class TokenRefreshStoreTestsPart2:
    def test_historical_receipt_failure_matches_counts_filters_and_retry_members(self):
        from psycopg.types.json import Jsonb
        batch = self.make_batch()
        run_id, _task_id = self.submit(batch)
        self.run_mocked_refresh(run_id, {"ok": False, "status": "failed", "error": "email_otp_failed",
            "live_check_driver": "protocol_v2", "roxy_fallback_allowed": False,
            "auth_diagnostics": {"operation": "email_otp", "failure_kind": "no_mail",
                                 "mailbox_error_code": "inbound_code_timeout"}})
        bulk.project_pending()
        target = bulk.list_targets(batch["id"])["items"][0]
        legacy = target["result"]
        legacy.update(state="attention_required", source_status="attention_required")
        legacy["result"].update(refresh_outcome="unconfirmed", confirmation="unconfirmed")
        legacy["contribution"] = {"state": "attention_required", "dimensions": {"account.token_refresh.unconfirmed": 1}}
        legacy["_metrics"] = {"account.token_refresh.unconfirmed": 1}
        with store._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {store._table('operation_batch_target_rounds')} SET outcome='attention_required',result=%s WHERE id=%s",
                        (Jsonb(legacy), target["target_round_id"]))
            for table in ("operation_batch_controls", "operation_batch_rounds"):
                cur.execute(f"UPDATE {store._table(table)} SET counts=%s,metrics=%s WHERE batch_id=%s",
                            (Jsonb({"attention_required": 1}), Jsonb({"account.token_refresh.unconfirmed": 1}), batch["id"]))
            cur.execute(f"UPDATE {store._table('operation_selection_targets')} SET current_contribution=%s WHERE id=%s",
                        (Jsonb({"attention_required": 1}), target["id"]))
        detail = bulk.get_batch(batch["id"])
        self.assertEqual(detail["counts"]["failed"], 1)
        self.assertNotIn("attention_required", detail["counts"])
        self.assertEqual(detail["metrics"]["account.token_refresh.failed"], 1)
        self.assertEqual(bulk.get_round(batch["id"], batch["round_id"])["counts"]["failed"], 1)
        self.assertEqual(bulk.list_rounds(batch["id"])["items"][0]["counts"]["failed"], 1)
        self.assertEqual(bulk.list_batches()["summary"]["failed_targets"], 1)
        filtered = bulk.list_targets(batch["id"], outcomes=["failed"], result_filters={"refresh_outcome": "failed"})["items"]
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["result"]["result"]["refresh_outcome"], "failed")
        self.assertEqual(filtered[0]["result"]["reason"]["summary"], "未收到新的验证码邮件")
        for source in ({"view": "current"}, {"view": "round", "round_id": batch["round_id"]}):
            retry = bulk.create_round(batch["id"], request_key=uuid.uuid4().hex, source=source,
                selection={"kind": "result_filter", "states": ["failed"],
                           "result_filters": {"refresh_outcome": "failed"}})
            self.assertEqual(bulk.freeze_round(retry["id"])["target_count"], 1)
        with facts.scope_1():
            observed_3 = facts.historical_receipt_failure_matches_counts_filters_and_retry_members_facts_3(target)
            self.assertEqual(observed_3["outcome"], "attention_required")
        self.assertEqual(store.get_run(run_id)["status"], "attention_required")

    def test_historical_generic_reason_uses_current_classifier_for_filter_and_retry(self):
        from psycopg.types.json import Jsonb
        batch = self.make_batch()
        run_id, _task_id = self.submit(batch)
        self.run_mocked_refresh(run_id, {"ok": False, "status": "failed", "error": "email_otp_failed",
            "live_check_driver": "protocol_v2", "roxy_fallback_allowed": False,
            "auth_diagnostics": {"operation": "email_otp", "failure_kind": "no_mail",
                                 "mailbox_error_code": "inbound_code_timeout"}})
        bulk.project_pending()
        row = bulk.list_targets(batch["id"])["items"][0]
        stored = row["result"]
        stored["reason"]["code"] = "request_unknown"
        token_refresh_scenario.historical_generic_reason_uses_current_classifier_for_filter_and_retry_database_9(row, stored)
        filtered = bulk.list_targets(batch["id"], outcomes=["failed"], reason_codes=["email_otp_failed"])["items"]
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["result"]["reason"]["summary"], "未收到新的验证码邮件")
        for source in ({"view": "current"}, {"view": "round", "round_id": batch["round_id"]}):
            retry = bulk.create_round(batch["id"], request_key=uuid.uuid4().hex, source=source,
                selection={"kind": "result_filter", "states": ["failed"], "reason_codes": ["email_otp_failed"]})
            self.assertEqual(bulk.freeze_round(retry["id"])["target_count"], 1)

    def test_historical_partial_result_matches_current_round_and_global_counts(self):
        from psycopg.types.json import Jsonb
        batch = self.make_batch()
        run_id, _task_id = self.submit(batch)
        self.run_mocked_refresh(run_id, {"ok": False, "status": "failed", "error": "email_otp_failed",
            "live_check_driver": "protocol_v2", "roxy_fallback_allowed": False})
        bulk.project_pending()
        target = bulk.list_targets(batch["id"])["items"][0]
        token_refresh_scenario.historical_partial_result_matches_current_round_and_global_counts_database_7(batch, run_id, target)
        self.assertEqual(bulk.get_batch(batch["id"])["counts"]["partial_success"], 1)
        self.assertEqual(bulk.get_round(batch["id"], batch["round_id"])["counts"]["partial_success"], 1)
        self.assertEqual(bulk.list_batches()["summary"]["failed_targets"], 0)
        self.assertEqual(bulk.list_rounds(batch["id"])["items"][0]["counts"]["partial_success"], 1)
        for round_id in (None, batch["round_id"]):
            rows = bulk.list_targets(batch["id"], round_id=round_id, outcomes=["partial_success"])["items"]
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["result"]["state"], "partial_success")
        retry = bulk.create_round(batch["id"], request_key=uuid.uuid4().hex, source={"view": "current"},
            selection={"kind": "result_filter", "states": ["partial_success"]})
        self.assertEqual(bulk.freeze_round(retry["id"])["target_count"], 1)
