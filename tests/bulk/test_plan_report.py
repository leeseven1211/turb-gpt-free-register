"""报告按账号当前轮次聚合；只在独立测试库验证 SQL 与 API。"""
from __future__ import annotations


from tests.support_pg import PostgresTestCase


from tests.bulk.plan_report_missing_runs_and_cases import PlanReportTestsPart1
from tests.bulk.plan_report_historical_events_restore_cases import PlanReportTestsPart2

class PlanReportTests(PlanReportTestsPart1, PlanReportTestsPart2, PostgresTestCase):
    pass


from tests.bulk.plan_report_elapsed_accepts_zero_cases import test_elapsed_accepts_zero_and_rejects_naive_or_unfinished_intervals
