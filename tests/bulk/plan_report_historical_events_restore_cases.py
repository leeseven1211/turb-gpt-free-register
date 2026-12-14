"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
import uuid
from unittest.mock import patch
from core.storage.operations import bulk, bulk_common as common
from webui.app import create_app
from tests.storage_support import plan_report_scenario
from tests.storage_support import plan_report_facts as facts


class PlanReportTestsPart2:
    def test_historical_events_restore_none_only_for_complete_last_owned_country_receipts(self):
        batch = self.batch(5)
        bulk.materialize_targets(batch["id"])
        rows = self.rows(batch["id"])
        summary = {"ok": True, "current_plan_type": "free", "plan_check_countries": ["JP", "US"],
                   "country_success_count": 2, "country_total_count": 2}
        runs = [self.attach(target, summary=summary) for target in rows]
        for run_id in runs[:4]:
            self.promotion_event(run_id, country="JP")
            self.promotion_event(run_id, country="US")
        # 完整2国明确none；后来US失败、截断、其他Run有记录分别不得伪报无优惠。
        self.promotion_event(runs[1], country="US", ok=False, event_no=2)
        self.promotion_event(runs[2], country="US", truncated=True, event_no=2)
        self.promotion_event(runs[3], country="US", offer=True, event_no=2)
        blocker = self.attach(rows[4], relation="external_blocker", summary=summary)
        self.promotion_event(blocker, country="JP")
        self.promotion_event(blocker, country="US")
        self.complete(batch)
        report = bulk.get_plan_report(batch["id"])
        self.assertEqual(report["offers"]["confirmed_no_offer_accounts"], 1)
        self.assertEqual(report["offers"]["with_offer_accounts"], 1)
        self.assertEqual(report["offers"]["unknown_accounts"], 3)
        self.assertEqual(report["offers"]["by_plan"], [{"plan": "plus", "accounts": 1,
            "kinds": [{"kind": "free_trial", "accounts": 1}]}])

    def test_historical_countryless_single_query_receipt_and_missing_events(self):
        batch = self.batch(2)
        bulk.materialize_targets(batch["id"])
        targets = self.rows(batch["id"])
        first = self.attach(targets[0], summary={"ok": True, "current_plan_type": "free"})
        self.attach(targets[1], summary={"ok": True, "current_plan_type": "free"})
        self.promotion_event(first)
        self.complete(batch)
        report = bulk.get_plan_report(batch["id"])
        self.assertEqual(report["offers"]["confirmed_no_offer_accounts"], 1)
        self.assertEqual(report["offers"]["unknown_accounts"], 1)

    def test_historical_event_restores_other_plan_after_summary_list_truncation(self):
        batch = self.batch(1)
        bulk.materialize_targets(batch["id"])
        target = self.rows(batch["id"])[0]
        run_id = self.attach(target, summary={"ok": True, "current_plan_type": "free",
            "account_promotions": [{"plan": "plus", "kind": "free_trial", "eligible": True}] * 120})
        # 根摘要刚好触及通用120项上限；已显示Plus不证明后面的Go没有优惠。
        uid = uuid.uuid4().hex
        detail = {"ok": True, "phase": "initial", "truncated": False, "account_promotions": [
            {"plan": "plus", "kind": "free_trial", "eligible": True},
            {"plan": "go", "kind": "discount", "eligible": True, "discount_percentage": 50}]}
        plan_report_scenario.historical_event_restores_other_plan_after_summary_list_truncation_database_7(detail, run_id, uid)
        self.complete(batch)
        report = bulk.get_plan_report(batch["id"])
        self.assertEqual(report["offers"]["with_offer_accounts"], 1)
        self.assertEqual(report["offers"]["by_plan"], [
            {"plan": "go", "accounts": 1, "kinds": [{"kind": "half_price", "accounts": 1}]},
            {"plan": "plus", "accounts": 1, "kinds": [{"kind": "free_trial", "accounts": 1}]}])

    def test_report_endpoint_readonly_authenticated_and_conditional(self):
        batch = self.batch(1)
        client = create_app(auth_code="report-isolated-test").test_client()
        path = f'/api/bulk/batches/{batch["id"]}/report'
        self.assertNotEqual(client.get(path).status_code, 200)
        headers = {"X-Auth-Code": "report-isolated-test"}
        first = client.get(path, headers=headers)
        self.assertEqual(first.status_code, 200, first.json)
        self.assertEqual(first.json["data"]["batch_id"], str(batch["id"]))
        self.assertEqual(first.json["data"]["view"]["kind"], "current")
        self.assertIn("ETag", first.headers)
        cached = client.get(path, headers={**headers, "If-None-Match": first.headers["ETag"]})
        self.assertEqual(cached.status_code, 304)
        bad = client.get(path + '?view=invalid', headers=headers)
        self.assertEqual(bad.status_code, 422)
        for key in ("access_token", "config_snapshot", "account_promotions", "email"):
            self.assertNotIn(key, first.data.decode())
        with facts.scope_1():
            observed_6 = facts.report_endpoint_readonly_authenticated_and_conditional_facts_6()
            self.assertEqual(observed_6["n"], 0)

    def test_all_other_catalog_operations_share_counts_timing_and_scope_metrics(self):
        cases = {
            "token_refresh": "account.token_refresh.unconfirmed",
            "password_setup": "account.password_setup.confirmed",
            "twofa_setup": "account.twofa_setup.confirmed",
            "codex_retry": "account.codex.credential_confirmed",
            "account_completion": "step.password.confirmed",
        }
        with patch("core.storage.operations.bulk_report._load_historical_promotions",
                   side_effect=AssertionError("非套餐报告不应读取优惠事件")), \
             patch("core.bulk_operations.plan_report_evidence.normalize_plan_report_evidence",
                   side_effect=AssertionError("非套餐报告不应归一化套餐证据")):
            for operation, metric in cases.items():
                with self.subTest(operation=operation):
                    batch = self.batch(2, operation=operation)
                    bulk.materialize_targets(batch["id"])
                    targets = self.rows(batch["id"])
                    self.attach(targets[0], seconds=10)
                    self.attach(targets[1], state="failed", seconds=30)
                    self.complete(batch)
                    with common.connect() as conn, conn.cursor() as cur:
                        cur.execute(f"UPDATE {common.table('operation_batch_controls')} SET metrics=%s::jsonb WHERE batch_id=%s",
                                    (common.dumps({metric: 2}), batch["id"]))
                        cur.execute(f"UPDATE {common.table('operation_batch_rounds')} SET metrics=%s::jsonb WHERE id=%s",
                                    (common.dumps({metric: 1}), batch["round_id"]))
                    report = bulk.get_task_report(batch["id"])
                    self.assertEqual(report["operation_key"], operation)
                    self.assertEqual(report["phase"], "completed")
                    self.assertEqual(report["totals"], {"accounts": 2, "success": 1, "failed": 1,
                        "partial_success": 0, "not_executed": 0, "cancelled": 0, "completed": 2, "active": 0})
                    self.assertEqual(report["duration"]["avg_seconds"], 20)
                    public_metric = metric.replace(".unconfirmed", ".failed")
                    self.assertEqual(report["business_summary"], {public_metric: 2})
                    historical = bulk.get_task_report(batch["id"], round_id=batch["round_id"])
                    self.assertEqual(historical["business_summary"], {public_metric: 1})
                    self.assertEqual(historical["view"]["round_id"], batch["round_id"])
                    for key in ("plans", "offers", "at_refresh"):
                        self.assertNotIn(key, report)

    def test_generic_route_serves_nonplan_scope_and_rejects_unknown_operation(self):
        batch = self.batch(1, operation="password_setup")
        other = self.batch(1, operation="twofa_setup")
        client = create_app(auth_code="report-isolated-test").test_client()
        path = f'/api/bulk/batches/{batch["id"]}/report'
        headers = {"X-Auth-Code": "report-isolated-test"}
        self.assertNotEqual(client.get(path).status_code, 200)
        response = client.get(path + f'?view=round&round_id={batch["round_id"]}', headers=headers)
        self.assertEqual(response.status_code, 200, response.json)
        self.assertEqual(response.json["data"]["operation_key"], "password_setup")
        self.assertEqual(response.json["data"]["view"]["round_id"], str(batch["round_id"]))
        wrong_scope = client.get(path + f'?view=round&round_id={other["round_id"]}', headers=headers)
        self.assertEqual(wrong_scope.status_code, 404)
        plan_report_scenario.generic_route_serves_nonplan_scope_and_rejects_unknown_operation_database_13(batch)
        unsupported = client.get(path, headers=headers)
        self.assertEqual(unsupported.status_code, 422)
        self.assertEqual(unsupported.json["error"]["code"], "report_operation_unsupported")
