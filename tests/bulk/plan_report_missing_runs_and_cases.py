"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Event
import uuid
from unittest.mock import patch
from core.storage.operations import bulk, bulk_common as common
from core.storage.operations.bulk_report import _CACHE, aggregate_report
from tests.storage_support import bulk_record_facts
from tests.storage_support import plan_report_scenario
from tests.storage_support import plan_report_facts as facts
from tests.storage_support import bulk_lifecycle_facts as lifecycle


class PlanReportTestsPart1:
    def setUp(self):
        lifecycle.reset_bulk_readiness()
        lifecycle.initialize_bulk_store()
        _CACHE.clear()
        settings = patch("core.bulk_operations.catalog.capture_settings",
                         return_value={"config_revision": "report-test", "effective_settings": {}})
        settings.start()
        self.addCleanup(settings.stop)

    def batch(self, count=3, *, operation="plan_check"):
        ids = bulk_record_facts.seed_accounts( [{"email": f"report-{uuid.uuid4().hex}@example.test",
            "created_at": "2026-10-15T12:00:00", "plan_check_ok": True, "plan_check_status": "success",
            "current_plan_type": "plus", "plus_promo_kind": "free_trial"} for _ in range(count)])
        selection = bulk.create_selection(request_key=uuid.uuid4().hex, source={"kind": "ids", "ids": ids},
            operation_key=operation, config_revision="report-test")
        bulk.freeze_selection(selection["id"])
        return bulk.create_batch(request_key=uuid.uuid4().hex, selection_id=selection["id"],
            selection_revision=1, operation_key=operation, parameters={}, config_revision="report-test")

    def rows(self, batch_id, round_id=None):
        return plan_report_scenario.rows_database_1(batch_id, round_id)

    def attach(self, target, *, state="success", start=0, seconds=10, relation="owned_root", generation=1, summary=None):
        base = datetime(2026, 11, 1, tzinfo=timezone.utc)
        started = base + timedelta(seconds=start) if start is not None else None
        ended = started + timedelta(seconds=seconds) if started is not None and seconds is not None else None
        uid = uuid.uuid4().hex
        with facts.scope_1():
            observed_1 = facts.attach_facts_1(state, target, uid)
            task_id = observed_1["id"]
            observed_2 = facts.attach_facts_2(ended, started, state, summary, target, task_id, uid)
            run_id = observed_2["id"]
            facts.attach_facts_3(generation, relation, run_id, target, task_id)
            if relation != "external_blocker":
                facts.attach_facts_4(ended, started, state, target)
        return run_id

    def complete(self, batch):
        plan_report_scenario.complete_database_1(batch)

    def promotion_event(self, run_id, *, country=None, ok=True, truncated=False, offer=False, event_no=1):
        rows = [{"plan": plan, "kind": "free_trial" if offer and plan == "plus" else "none",
                 "eligible": offer and plan == "plus", "stale": False} for plan in ("go", "plus")]
        detail = {"ok": ok, "phase": "initial", "account_promotions": rows, "truncated": truncated}
        if country:
            detail["country"] = country
        plan_report_scenario.promotion_event_database_4(detail, event_no, run_id)

    def test_missing_runs_and_implicit_members_do_not_use_account_cached_promotions(self):
        batch = self.batch(5)
        bulk.materialize_targets(batch["id"], limit=2)
        report = bulk.get_plan_report(batch["id"])
        self.assertEqual(report["totals"]["accounts"], 5)
        self.assertEqual(report["totals"]["active"], 5)
        self.assertEqual(report["plans"], [{"plan": "unknown", "accounts": 5}])
        self.assertEqual(report["offers"]["with_offer_accounts"], 0)
        self.assertEqual(report["offers"]["unknown_accounts"], 5)
        self.assertIsNone(report["duration"]["avg_seconds"])
        self.assertEqual(report["duration"]["sample_count"], 0)
        report = bulk.get_plan_report(batch["id"], round_id=batch["round_id"])
        self.assertEqual(report["totals"]["accounts"], 5)

    def test_duration_uses_owned_chain_elapsed_not_sum_or_external_blocker(self):
        batch = self.batch(3)
        bulk.materialize_targets(batch["id"])
        targets = self.rows(batch["id"])
        self.attach(targets[0], start=0, seconds=10)
        self.attach(targets[0], start=5, seconds=25, relation="owned_child", generation=2)
        self.attach(targets[0], start=-500, seconds=1000, relation="external_blocker")
        self.attach(targets[1], state="failed", seconds=50)
        self.attach(targets[2], state="running", seconds=None)
        report = bulk.get_plan_report(batch["id"])
        self.assertEqual(report["duration"], {"sample_count": 2, "missing_count": 0,
            "avg_seconds": 40.0, "min_seconds": 30.0, "max_seconds": 50.0,
            "measurement": "account_execution_elapsed"})
        self.assertEqual(report["totals"], {"accounts": 3, "success": 1, "failed": 1, "partial_success": 0,
            "cancelled": 0, "not_executed": 0, "completed": 2, "active": 1})

    def test_incomplete_terminal_timestamps_are_missing_not_zero(self):
        batch = self.batch(3)
        bulk.materialize_targets(batch["id"])
        targets = self.rows(batch["id"])
        self.attach(targets[0], seconds=None)
        self.attach(targets[1], seconds=-1)
        self.attach(targets[2], state="cancelled", start=None)
        self.complete(batch)
        report = bulk.get_plan_report(batch["id"])
        self.assertEqual(report["phase"], "completed")
        self.assertEqual(report["duration"]["missing_count"], 2)
        self.assertEqual(report["duration"]["sample_count"], 0)
        self.assertIsNone(report["duration"]["min_seconds"])

    def test_current_retry_scope_replaces_one_account_and_history_remains_fixed(self):
        batch = self.batch(3)
        bulk.materialize_targets(batch["id"])
        for target in self.rows(batch["id"]):
            self.attach(target, seconds=30)
        self.complete(batch)
        roots = bulk.list_targets(batch["id"])["items"]
        retry = bulk.create_round(batch["id"], request_key=uuid.uuid4().hex, source={"view": "current"},
            selection={"kind": "targets", "target_ids": [roots[0]["id"]]})
        bulk.freeze_round(retry["id"])
        # 尚未展开的重跑成员已替换旧结果；旧首轮仍有3个成功。
        current = bulk.get_plan_report(batch["id"])
        self.assertEqual(current["totals"]["accounts"], 3)
        self.assertEqual(current["totals"]["success"], 2)
        self.assertEqual(current["totals"]["active"], 1)
        self.assertEqual(current["duration"]["sample_count"], 2)
        old = bulk.get_plan_report(batch["id"], round_id=batch["round_id"])
        self.assertEqual(old["totals"]["success"], 3)
        self.assertEqual(old["phase"], "completed")
        retry_report = bulk.get_plan_report(batch["id"], round_id=retry["id"])
        self.assertEqual(retry_report["totals"]["accounts"], 1)
        self.assertEqual(retry_report["duration"]["sample_count"], 0)

    def test_scope_rejects_other_batch_round_and_other_operation(self):
        one, other = self.batch(1), self.batch(1)
        with self.assertRaises(common.BulkError) as error:
            bulk.get_plan_report(one["id"], round_id=other["round_id"])
        self.assertEqual(error.exception.status, 404)
        unsupported = self.batch(1, operation="token_refresh")
        with self.assertRaises(common.BulkError) as error:
            bulk.get_plan_report(unsupported["id"])
        self.assertEqual(error.exception.code, "report_operation_unsupported")

    def test_offer_and_refresh_counts_deduplicate_countries_without_using_failed_snapshot(self):
        batch = self.batch(4)
        bulk.materialize_targets(batch["id"])
        targets = self.rows(batch["id"])
        summaries = [
            {"ok": True, "current_plan_type": "free", "auto_refresh_at": {"attempted": True,
             "ok": True, "status": "success", "reason": "token_local_expired"},
             "account_promotions": [{"plan": "plus", "kind": "free_trial", "eligible": True, "country": country}
                                    for country in ("JP", "US")],
             "plan_report_evidence": {"version": 1, "promotion_complete": True, "at_refresh_observed": True,
                                      "offers_by_plan": {"plus": ["free_trial", "free_trial"], "go": ["half_price"]}}},
            {"ok": True, "current_plan_type": "free", "plan_check_partial": True,
             "auto_refresh_at": {"attempted": True, "ok": False, "status": "failed", "reason": "token_missing"},
             "account_promotions": [{"plan": "plus", "kind": "free_trial", "eligible": True}]},
            {"ok": True, "current_plan_type": "plus", "plan_report_evidence": {"version": 1,
             "promotion_complete": True, "confirmed_none": True, "offers_by_plan": {}, "at_refresh_observed": True}},
            {"ok": True, "current_plan_type": "pro", "account_promotions": [
                {"plan": "plus", "kind": "free_trial", "eligible": True}]},
        ]
        for target, state, summary in zip(targets, ("success", "partial_success", "success", "failed"), summaries):
            self.attach(target, state=state, summary=summary)
        self.complete(batch)
        report = bulk.get_plan_report(batch["id"])
        self.assertEqual(report["offers"], {"with_offer_accounts": 2, "confirmed_no_offer_accounts": 1,
            "unknown_accounts": 1, "by_plan": [
                {"plan": "go", "accounts": 1, "kinds": [{"kind": "half_price", "accounts": 1}]},
                {"plan": "plus", "accounts": 2, "kinds": [{"kind": "free_trial", "accounts": 2}]}]})
        self.assertEqual(report["plans"], [{"plan": "free", "accounts": 2}, {"plan": "plus", "accounts": 1},
            {"plan": "unknown", "accounts": 1}])
        self.assertEqual(report["at_refresh"], {"expired_accounts": 1, "missing_token_accounts": 1,
            "invalid_accounts": 0, "attempted_accounts": 2, "succeeded_accounts": 1, "failed_accounts": 1,
            "pending_accounts": 0, "not_needed_accounts": 1, "unknown_accounts": 1, "not_executed_accounts": 0})

    def test_cached_reports_are_detached_and_change_after_projection_revision(self):
        batch = self.batch(1)
        report = bulk.get_plan_report(batch["id"])
        report["totals"]["accounts"] = -1
        self.assertEqual(bulk.get_plan_report(batch["id"])["totals"]["accounts"], 1)
        plan_report_scenario.cached_reports_are_detached_and_change_after_projection_revision_database_5(batch)
        fresh = bulk.get_plan_report(batch["id"])
        self.assertGreater(fresh["summary_revision"], report["summary_revision"])

    def test_completed_report_cache_reuses_result_until_control_or_projection_changes(self):
        batch = self.batch(1)
        bulk.materialize_targets(batch["id"])
        target = self.rows(batch["id"])[0]
        self.attach(target)
        self.complete(batch)
        first = bulk.get_plan_report(batch["id"])
        with patch("core.storage.operations.bulk_report.time.monotonic", return_value=10**20):
            self.assertEqual(first["generated_at"], bulk.get_plan_report(batch["id"])["generated_at"])
        with patch("core.storage.operations.bulk_report.aggregate_report", wraps=aggregate_report) as aggregate:
            with common.connect() as conn, conn.cursor() as cur:
                cur.execute(f"UPDATE {common.table('operation_batch_controls')} "
                            "SET control_revision=control_revision+1 WHERE batch_id=%s", (batch["id"],))
            fresh = bulk.get_plan_report(batch["id"])
            self.assertNotEqual(first["generated_at"], fresh["generated_at"])
            with common.connect() as conn, conn.cursor() as cur:
                cur.execute(f"""INSERT INTO {common.table('operation_projection_outbox')}
                  (event_key,consumer_kind,target_round_id,source_kind,source_id,source_revision,event_kind)
                  VALUES ('report-cache-pending','bulk_target',%s,'target_round',%s,1,'fact_changed')""",
                            (target["id"], target["id"]))
            pending = bulk.get_plan_report(batch["id"])
            self.assertEqual({"state": "syncing", "pending_targets": 1}, pending["projection"])
            self.assertEqual(2, aggregate.call_count)

    def test_completed_report_concurrent_reads_share_one_aggregation(self):
        batch = self.batch(1)
        bulk.materialize_targets(batch["id"])
        self.attach(self.rows(batch["id"])[0])
        self.complete(batch)
        calculating, waiting, release = Event(), Event(), Event()

        def aggregate(*args, **kwargs):
            calculating.set()
            if not release.wait(timeout=10):
                raise TimeoutError("测试未释放报告聚合")
            return aggregate_report(*args, **kwargs)

        class ObservedFuture(Future):
            def result(self, timeout=None):
                waiting.set()
                return super().result(timeout)

        with patch("core.storage.operations.bulk_report.aggregate_report", side_effect=aggregate) as observed, \
             patch("core.storage.operations.bulk_report.Future", ObservedFuture), ThreadPoolExecutor(2) as executor:
            leader = executor.submit(bulk.get_task_report, batch["id"])
            try:
                self.assertTrue(calculating.wait(timeout=10))
                follower = executor.submit(bulk.get_plan_report, batch["id"])
                self.assertTrue(waiting.wait(timeout=10))
            finally:
                release.set()
            first, second = leader.result(timeout=10), follower.result(timeout=10)
            self.assertEqual(first, second)
            self.assertIsNot(first["totals"], second["totals"])
            self.assertEqual(1, observed.call_count)
