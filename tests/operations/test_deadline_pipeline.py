"""期限游标受限 pipeline 的结果、事务、异常及兼容模式回归。"""
import json

from tests.support_pg import PostgresTestCase
from tests.storage_support.deadline_pipeline import (
    check_autocommit_fallback, check_failures, check_results, compare_round_trips,
)


class DeadlinePipelineTests(PostgresTestCase):
    def test_results_and_existing_execution_modes(self):
        print("期限pipeline结果 " + json.dumps(check_results(), ensure_ascii=False), flush=True)

    def test_errors_and_savepoint_recovery(self):
        print("期限pipeline异常 " + json.dumps(check_failures(), ensure_ascii=False), flush=True)

    def test_ten_interleaved_pairs(self):
        print("期限pipeline微测 " + json.dumps(compare_round_trips(), ensure_ascii=False), flush=True)

    def test_autocommit_keeps_original_execution(self):
        print("期限pipeline兼容 " + json.dumps(check_autocommit_fallback(), ensure_ascii=False), flush=True)
