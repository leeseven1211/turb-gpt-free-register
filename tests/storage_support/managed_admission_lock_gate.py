"""准入锁链的多连接门闩与运行时行锁顺序观察。"""
from core.storage.operations import managed_admission_lock_chain as candidate, store
from core.storage.orm import runtime_access as entities
from tests.storage_support.isolation import require_isolated
from tests.storage_support.managed_admission_lock_chain import FIELDS, LAYERS, _model_key, explain, walk_plan


def _assert_gate_before_lock_after_sort(plan, layer):
    """只接受门闩在 LockRows 下方且 Sort 上方的计划，防止无效运行时证明。"""
    import json
    cte = next(node for node in walk_plan(plan) if node.get("Subplan Name") == f"CTE locked_{layer}")
    lock = next(node for node in walk_plan(cte) if node["Node Type"] == "LockRows")
    paths = []

    def visit(node, path):
        current = [*path, node["Node Type"]]
        if "pg_advisory_xact_lock" in json.dumps(node.get("Output", [])):
            paths.append(current)
        for child in node.get("Plans", []):
            visit(child, current)

    for child in lock.get("Plans", []):
        if child.get("Parent Relationship") in ("InitPlan", "SubPlan"):
            continue
        visit(child, [])
    if not paths or any("Sort" in kind for kind in max(paths, key=len)):
        raise AssertionError("门闩投影不在 LockRows 下方/Sort 上方，本计划不能用来证明物理锁序")


def runtime_order_observation(pending, layer):
    """第三连接在门闩阻塞期间观察锁序；连接与事务均由测试支撑层持有。"""
    from concurrent.futures import ThreadPoolExecutor
    from queue import Queue
    from threading import Event
    from time import monotonic
    from unittest.mock import patch
    from uuid import uuid4
    from psycopg.errors import LockNotAvailable
    from sqlalchemy import BigInteger, case, func, literal, select

    require_isolated()
    actual_columns, (gate_model, gate_key) = candidate._columns, _model_key(layer)
    gate_identity = max(row[FIELDS[LAYERS.index(layer)]] for row in pending.values())
    gate_number = uuid4().int % (2 ** 62)
    ready = Queue(1)

    def columns(model, **kwargs):
        result = actual_columns(model, **kwargs)
        if model.__table__.name == gate_model.__table__.name:
            result = [*result, case((getattr(model, gate_key.key) == gate_identity,
                func.pg_advisory_xact_lock(literal(gate_number, BigInteger)))).label("test_lock_gate")]
        return result

    def worker():
        with store._connect() as conn:
            conn.execute("SET LOCAL statement_timeout='5s'")
            ready.put(conn.execute("SELECT pg_backend_pid() AS pid").fetchone()["pid"])
            try:
                return candidate._lock_layers(conn, pending)
            finally:
                conn.rollback()

    observations = {}
    with patch.object(candidate, "_columns", columns):
        _assert_gate_before_lock_after_sort(explain(pending), layer)
        with ThreadPoolExecutor(1) as pool, store._connect() as holder:
            holder.execute("SELECT pg_advisory_xact_lock(%s)", (gate_number,))
            future = pool.submit(worker)
            try:
                pid, deadline = ready.get(timeout=3), monotonic() + 3
                with store._connect() as observer:
                    while not observer.execute("SELECT EXISTS(SELECT 1 FROM pg_locks WHERE pid=%s "
                        "AND locktype='advisory' AND classid=%s AND objid=%s AND objsubid=1 "
                        "AND NOT granted) AS waiting",
                        (pid, gate_number >> 32, gate_number & 0xffffffff)).fetchone()["waiting"]:
                        if future.done() or monotonic() >= deadline:
                            raise AssertionError("候选没有进入验证门闩")
                        Event().wait(.01)
                    for current, field in zip(LAYERS, FIELDS):
                        model, key = _model_key(current)
                        for identity in sorted({row[field] for row in pending.values() if row[field] is not None}):
                            busy = False
                            try:
                                with observer.transaction():
                                    entities.rows(observer, select(key).where(key == identity)
                                                  .with_for_update(of=model, nowait=True))
                            except LockNotAvailable:
                                busy = True
                            observations[current, identity] = busy
                    observer.rollback()  # 放开观察者取得的空闲行，再释放门闩。
            finally:
                holder.rollback()
                future.result(timeout=3)
    return gate_identity, observations
