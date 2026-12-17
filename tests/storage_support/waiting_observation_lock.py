"""等待提示的真实事务锁、请求身份与并发回归场景。"""
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from unittest.mock import patch

from sqlalchemy import select

from core.storage import postgres
from core.storage.operations import permits
from core.storage.orm import runtime_access as orm
from core.storage.orm.execution_entities import ExecutionRequest as Request
from tests.storage_support.isolation import require_isolated


class WaitingObservationScenario:
    def __init__(self):
        require_isolated()
        permits.ensure_tables()

    @staticmethod
    def request(key):
        return {"execution_key": key, "task_type": "plan_check", "batch_key": "test-observation"}

    @staticmethod
    def scopes():
        return [{"kind": "global", "key": "deployment", "limit": 50}]

    def observe(self, keys, *, distinct_reasons=False):
        require_isolated()
        return permits.observe_waiting_many([self.request(key) for key in keys],
            policy=lambda conn: [(self.scopes(), 1, [key] if distinct_reasons else []) for key in keys])

    @contextmanager
    def admission_held(self):
        require_isolated()
        with postgres.connect() as conn:
            permits.admission_lock(conn)
            yield

    @contextmanager
    def actual_request_held(self, key):
        require_isolated()
        with postgres.connect() as conn, conn.cursor() as cur:
            permits._record_request(cur, **self.request(key), scopes=self.scopes(),
                                    reasons=["account_busy"], observed_only=False)
            row = orm.first(conn, select(*orm.columns(Request)).where(Request.execution_key == key))
            yield row

    def actual_request(self, key):
        require_isolated()
        with postgres.connect() as conn:
            return orm.first(conn, select(*orm.columns(Request)).where(Request.execution_key == key))

    def observe_actual_request_race(self, key):
        """观察者先读不到未提交的真实请求，再验证冲突更新仍不能覆盖它。"""
        read, resume = Event(), Event()
        original_rows = orm.rows

        def rows(conn, statement, **kwargs):
            result = original_rows(conn, statement, **kwargs)
            if any(getattr(table, "name", None) == Request.__tablename__ for table in statement.get_final_froms()):
                read.set()
                if not resume.wait(5):
                    raise AssertionError("观察者读取后未获准继续")
            return result

        with ThreadPoolExecutor(max_workers=1) as pool, patch.object(orm, "rows", rows):
            try:
                with self.actual_request_held(key) as original:
                    future = pool.submit(self.observe, [key])
                    if not read.wait(3):
                        raise AssertionError("观察者未读到独立快照")
                resume.set()
                future.result(timeout=3)
            finally:
                resume.set()
        return original, self.actual_request(key)

    def parallel_reverse_observers(self, rounds=12):
        require_isolated()
        barrier = Barrier(2)

        def observe(reverse):
            for index in range(rounds):
                keys = [f"observe-{index}-{suffix}" for suffix in ("a", "b", "c")]
                barrier.wait(timeout=5)
                self.observe(list(reversed(keys)) if reverse else keys)
            return True

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(observe, reverse) for reverse in (False, True)]
            return [future.result(timeout=20) for future in futures]

    def parallel_mixed_writes(self, rounds=12):
        """两个观察者对相同键做相反删除/更新，复现跨操作类别的锁序。"""
        from core.storage.operations.permit_admission import _write_observations

        require_isolated()
        for index in range(rounds):
            self.observe([f"mixed-{index}-{key}" for key in ("a", "b", "m", "z")])
        barrier = Barrier(2)

        def write(reverse):
            for index in range(rounds):
                changed_keys = ("z", "b") if reverse else ("m", "a")
                cleared_keys = ("m", "a") if reverse else ("z", "b")
                changed = [{**self.request(f"mixed-{index}-{key}"), "scopes": self.scopes(),
                            "blocked_by": ["executor_capacity"]} for key in changed_keys]
                cleared = [f"mixed-{index}-{key}" for key in cleared_keys]
                barrier.wait(timeout=5)
                with postgres.connect() as conn:
                    _write_observations(conn, changed, cleared)
            return True

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(write, reverse) for reverse in (False, True)]
            return [future.result(timeout=20) for future in futures]

    def check_special_key_order(self):
        """固定 C 排序规则，使集合写入与 Python 分段边界采用相同顺序。"""
        from core.storage.operations.permit_admission import _write_observations
        from sqlalchemy.dialects import postgresql

        keys, statements = ["order-中", "order-a", "order-A", "order-ä"], []
        original = orm.change

        def measured(conn, statement, **kwargs):
            if getattr(statement, "is_insert", False):
                statements.append(str(statement.compile(dialect=postgresql.dialect())))
            return original(conn, statement, **kwargs)

        changed = [{**self.request(key), "scopes": self.scopes(), "blocked_by": ["executor_capacity"]}
                   for key in keys]
        with postgres.connect() as conn, patch.object(orm, "change", measured):
            _write_observations(conn, changed, [])
        return len(statements) == 1 and 'ORDER BY s.execution_key COLLATE "C"' in statements[0]
