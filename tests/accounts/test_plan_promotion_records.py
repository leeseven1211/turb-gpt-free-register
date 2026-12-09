# -*- coding: utf-8 -*-
"""验证 Go / Plus / Team 活动证据随每次查询保存，且历史任务不会被覆盖。"""
from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from core import db
from core.accounts.plans import service as plan_check_service
from core.storage import records as record_store
from core.operations import run_log as task_run_log
from core.accounts.plans.client import parse_accounts_check
from core.operations import task_gateway
from core.storage.operations import store as operation
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture


class PlanPromotionLogSummaryTests(TestCase):
    def test_other_promotion_keeps_the_returned_duration(self):
        result = parse_accounts_check({"accounts": {"default": {
            "account": {"plan_type": "free"},
            "eligible_promo_campaigns": {"team": {"id": "team-special", "metadata": {
                "duration": {"num_periods": 3, "period": "month"},
            }}},
        }}})
        self.assertIn("Team：其他优惠 3 个月", plan_check_service._plan_promotion_log_summary(result))

    def test_other_promotion_keeps_nonstandard_returned_duration_units(self):
        for period, expected in (("MONTH", "3 个月"), ("months", "3 months"), ("季度", "3 季度")):
            with self.subTest(period=period):
                message = plan_check_service._plan_promotion_log_summary({"account_promotions": [{
                    "plan": "team", "kind": "other_promo", "duration_num_periods": 3,
                    "duration_period": period,
                }]})
                self.assertIn(f"Team：其他优惠 {expected}", message)


class PlanPromotionRecordsTests(PostgresTestCase):
    def setUp(self):
        log_dir = tempfile.TemporaryDirectory()
        self.addCleanup(log_dir.cleanup)
        for name, value in (
            ("_LOG_ROOT", Path(log_dir.name)),
            ("_TASK_LOG_ROOT", Path(log_dir.name) / "tasks"),
        ):
            log_patch = patch.object(task_run_log, name, value)
            log_patch.start()
            self.addCleanup(log_patch.stop)
        task_gateway.init()
        operation.reset_ready()
        operation.init()
        self.settlement_fixture = install_native_settlement_fixture(self)
        plan_check_service.register_operation_handlers()
        self.account_id = record_store.insert_row(record_store.ACCOUNTS, {
            "email": "promotion-records@example.test", "access_token": "synthetic-token",
            "current_plan_type": "free", "plan_check_status": "success",
        })

    def _execute(self, campaigns, *, query_result=None, countries=None):
        result = parse_accounts_check({"accounts": {"default": {
            "account": {"account_id": "synthetic-account", "plan_type": "free"},
            "eligible_promo_campaigns": campaigns,
        }}})
        result["http_status"] = 200
        if query_result is not None:
            result = query_result
        self.assertTrue(db.claim_account_plan_check(acc_id=self.account_id, trigger="test_records"))
        task = operation.create_runtime_task(
            task_type="plan_check", account_id=self.account_id,
            email="promotion-records@example.test", trigger="test_records",
            data={"countries": countries} if countries is not None else {},
        )
        route = SimpleNamespace(
            proxy_url=None, public_dict=lambda: {"network_route": "direct", "proxy_region": "JP"}, release=Mock(),
        )
        with (
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
            patch.object(plan_check_service, "_query_account_plan", return_value=result),
            patch.object(plan_check_service, "check_account_plan", return_value=result),
            patch.object(plan_check_service, "_wait_for_rate_slot"),
        ):
            outcome = task_gateway._execute_operation_handler("plan_check", int(task["id"]))
            self.settlement_fixture.wait_for_run_released(int(task["run"]["id"]))
        self.assertEqual(outcome["status"], "success")
        return operation.get_run(int(task["run"]["id"]))

    def test_country_success_log_shows_team_plus_and_go_results_without_expanding(self):
        run = self._execute({
            "team": {"id": "team-1-month-free", "metadata": {
                "discount": {"percentage": 100},
                "duration": {"num_periods": 1, "period": "month"},
            }},
            "plus": {"id": "plus-50-pct-off", "metadata": {
                "discount": {"percentage": 50},
                "duration": {"num_periods": 2, "period": "month"},
            }},
        }, countries=["JP"])
        logs = operation.read_task_run_log(int(run["task_id"]), int(run["id"]), cursor=0)["items"]
        success = next(item for item in logs if item["message"].startswith("JP 套餐查询成功"))
        self.assertIn("Team：免费试用 1 个月", success["message"])
        self.assertIn("Plus：五折 2 个月", success["message"])
        self.assertIn("Go：无优惠", success["message"])
        detail = success["fields"]
        self.assertEqual("free", detail["current_plan_type"])
        self.assertEqual("JP", detail["country"])
        team = next(item for item in detail["account_promotions"] if item["plan"] == "team")
        self.assertEqual("team-1-month-free", team["campaign_id"])
        self.assertEqual(100, team["discount_percentage"])
        self.assertNotIn("[truncated]", str(detail))
        self.assertEqual(100, detail["campaigns"][0]["discount_percentage"])
        events = operation.list_task_events(int(run["task_id"]), run_id=int(run["id"]))["items"]
        event = next(item for item in events if item["message"].startswith("JP 套餐查询成功"))
        self.assertEqual(detail["account_promotions"], event["detail"]["account_promotions"])

    def test_country_completion_log_also_shows_the_offer_results(self):
        run = self._execute({"team": {"id": "team-1-month-free", "metadata": {
            "duration": {"num_periods": 1, "period": "month"},
        }}}, countries=["JP"])
        logs = operation.read_task_run_log(int(run["task_id"]), int(run["id"]), cursor=0)["items"]
        complete = next(item for item in logs if item["message"].startswith("国家查询完成"))
        self.assertIn("JP：Team：免费试用 1 个月", complete["message"])
        self.assertIn("Plus：无优惠", complete["message"])
        self.assertEqual(1, complete["fields"]["country_success_count"])
        team = next(item for item in complete["fields"]["account_promotions"] if item["plan"] == "team")
        self.assertEqual("JP", team["country"])
        self.assertFalse(team["stale"])

    def test_default_route_success_log_shows_team_and_plus_separately(self):
        run = self._execute({"team": {"id": "team-1-month-free"}})
        logs = operation.read_task_run_log(int(run["task_id"]), int(run["id"]), cursor=0)["items"]
        success = next(item for item in logs if item.get("event_type") == "stage.success"
                       and item.get("stage") == "plan_check")
        self.assertIn("Team：免费试用", success["message"])
        self.assertIn("Plus：无优惠", success["message"])

    def test_country_success_log_uses_this_response_instead_of_historical_offer(self):
        self._execute({"team": {"id": "team-old-free"}})
        run = self._execute({}, countries=["JP"])
        logs = operation.read_task_run_log(int(run["task_id"]), int(run["id"]), cursor=0)["items"]
        success = next(item for item in logs if item["message"].startswith("JP 套餐查询成功"))
        self.assertIn("Team：无优惠", success["message"])
        self.assertNotIn("免费试用", success["message"])
        self.assertNotIn("team-old-free", str(success["fields"]))

    def test_country_success_log_marks_missing_team_as_unrecorded(self):
        run = self._execute({}, countries=["JP"], query_result={
            "ok": True, "http_status": 200, "current_plan_type": "free",
            "account_promotions": [{"plan": "plus", "kind": "free_trial", "eligible": True}],
        })
        logs = operation.read_task_run_log(int(run["task_id"]), int(run["id"]), cursor=0)["items"]
        success = next(item for item in logs if item["message"].startswith("JP 套餐查询成功"))
        self.assertIn("Team：未记录", success["message"])
        self.assertNotIn("Team：无优惠", success["message"])

    def test_registration_recheck_saves_initial_go_offer_in_separate_event(self):
        first = parse_accounts_check({"accounts": {"default": {
            "account": {"plan_type": "free"},
            "eligible_promo_campaigns": {"go": {"id": "go-free", "metadata": {
                "discount": {"percentage": 100},
                "duration": {"num_periods": 1, "period": "month"},
            }}},
        }}})
        second = parse_accounts_check({"accounts": {"default": {
            "account": {"plan_type": "free"}, "eligible_promo_campaigns": {},
        }}})
        first["http_status"] = second["http_status"] = 200
        with (
            patch.object(plan_check_service, "check_account_plan", side_effect=[first, second]),
            patch.object(plan_check_service, "_registration_recheck_delay", return_value=1),
            patch.object(plan_check_service, "_wait_for_rate_slot"),
            patch.object(plan_check_service.time, "sleep"),
        ):
            result = plan_check_service._query_account_plan(
                email="promotion-records@example.test", access_token="synthetic-token",
                trigger="registration_auto", proxy=None, timezone_offset_min="-",
            )
        self.assertEqual(result["promotion_query_history"][0]["account_promotions"][0]["kind"], "free_trial")
        self.assertEqual(result["promotion_query_history"][1]["account_promotions"][0]["kind"], "none")
        run = self._execute({}, query_result=result)
        events = operation.list_task_events(int(run["task_id"]), run_id=int(run["id"]))["items"]
        records = [event["detail"] for event in events if event["event_type"] == "promotion.query.recorded"]
        self.assertEqual([record["phase"] for record in records], ["initial", "registration_recheck"])
        self.assertEqual(records[0]["campaigns"][0]["discount_percentage"], 100)
        self.assertEqual(records[0]["account_promotions"][0]["kind"], "free_trial")
        self.assertEqual(records[1]["account_promotions"][0]["kind"], "none")
        self.assertNotIn("[truncated]", str(records))

    def test_history_preserves_each_response_and_untruncated_campaign_numbers(self):
        campaigns = {
            "go": {"id": "go-1-month-free", "metadata": {
                "discount": {"percentage": 100},
                "duration": {"num_periods": 1, "period": "month"},
            }},
            "plus": {"id": "plus-50-pct-off", "metadata": {
                "discount": {"percentage": 50},
                "duration": {"num_periods": 2, "period": "month"},
            }},
            "team": {"id": "team-1-month-free", "metadata": {
                "title": "Try Business free for 1 month",
                "discount": {"percentage": 100},
                "duration": {"num_periods": 1, "period": "month"},
            }},
        }
        first = self._execute(campaigns)
        saved = first["result_summary"]
        self.assertEqual([p["kind"] for p in saved["account_promotions"]], ["free_trial", "discount", "free_trial"])
        self.assertEqual(saved["account_promotions"][2]["campaign_id"], "team-1-month-free")
        self.assertNotIn("[truncated]", str(saved["promotion_query_snapshot"]))
        self.assertIn("100", str(saved["promotion_query_snapshot"]))
        self.assertIn("50", str(saved["promotion_query_snapshot"]))
        second = self._execute({})
        self.assertTrue(all(p["kind"] == "none" for p in second["result_summary"]["account_promotions"]))
        self.assertEqual(operation.get_run(int(first["id"]))["result_summary"], saved)
        self.assertEqual(db.get_account(self.account_id)["account_promotions"], second["result_summary"]["account_promotions"])

    def test_summary_drops_unrelated_credentials_and_reports_both_plans(self):
        result = {
            "ok": True, "http_status": 200,
            "account_promotions": [{"plan": "go", "kind": "none"}],
            "promotion_query_snapshot": {"version": 1, "campaigns": []},
            "access_token": "synthetic-secret", "email": "private@example.test",
        }
        summary = plan_check_service._plan_result_summary(result)
        self.assertEqual(summary["account_promotions"], result["account_promotions"])
        self.assertEqual(summary["promotion_query_snapshot"], result["promotion_query_snapshot"])
        self.assertNotIn("access_token", summary)
        self.assertNotIn("email", summary)

    def test_failed_recheck_preserves_initial_offer_and_redacted_failure_record(self):
        first = parse_accounts_check({"accounts": {"default": {
            "account": {"plan_type": "free"},
            "eligible_promo_campaigns": {"go": {"id": "go-free", "metadata": {
                "discount": {"percentage": 100},
            }}},
        }}})
        second = {
            "ok": False, "http_status": None,
            "error": "DNS 超时 https://user:secret@proxy.test password=private private@example.test",
        }
        with (
            patch.object(plan_check_service, "check_account_plan", side_effect=[first, second]),
            patch.object(plan_check_service, "_registration_recheck_delay", return_value=1),
            patch.object(plan_check_service, "_wait_for_rate_slot"),
            patch.object(plan_check_service.time, "sleep"),
        ):
            result = plan_check_service._query_account_plan(
                email="promotion-records@example.test", access_token="synthetic-token",
                trigger="registration_auto", proxy=None, timezone_offset_min="-",
            )
        self.assertTrue(result["ok"])
        self.assertEqual(result["account_promotions"][0]["kind"], "free_trial")
        run = self._execute({}, query_result=result)
        events = operation.list_task_events(int(run["task_id"]), run_id=int(run["id"]))["items"]
        records = [event["detail"] for event in events if event["event_type"] == "promotion.query.recorded"]
        error = records[1]["error"]
        self.assertIn("DNS 超时", error)
        for private in ("user:secret", "password=private", "private@example.test"):
            self.assertNotIn(private, error)
