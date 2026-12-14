"""测试共用替身与夹具；保留原隔离和断言语义。"""
from __future__ import annotations
from core.operations import concurrency
from tests.storage_support import bulk_lifecycle_facts as lifecycle


def _compete_for_last_slot(start, stop, results, name):
    start.wait(10)
    admitted = concurrency.try_admit_and_claim(
        execution_key=name, task_type="live_check", claim=lambda conn, execution_id: {"id": 1},
    )
    results.put(admitted.admitted)
    stop.wait(15)
    if admitted.context:
        concurrency.release_execution(admitted.context)
    lifecycle.close_test_pools()
