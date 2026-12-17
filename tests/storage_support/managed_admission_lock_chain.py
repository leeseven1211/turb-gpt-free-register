"""准入锁链的隔离建数、锁竞争、SQL 计量和执行计划断言。"""
from contextlib import contextmanager
from unittest.mock import patch
from sqlalchemy import select, update
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.sql.expression import ClauseElement, Executable
from core.storage import records
from core.storage.operations import managed_admission_locks as original, managed_admission_lock_chain as candidate, store
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_bulk_models import OperationBatchControl as Control, OperationBatchRound as Round
from core.storage.orm.operation_bulk_models import OperationTargetRound as Target
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task
from core.storage.orm.record_entities import record_model
from tests.storage_support import managed_claim_fast as batch_facts
from tests.storage_support.isolation import require_isolated

LAYERS = ("controls", "targets", "accounts", "tasks", "runs")
FIELDS = ("_batch_id", "_target_id", "account_id", "task_id", "id")



def locate(runs, *, reverse=False):
    require_isolated()
    ids = [row["id"] for row in runs]
    with store._connect() as conn:
        located = original._located(conn, ids)
    return {index: located[key] for index, key in enumerate(list(reversed(ids)) if reverse else ids)}


def _model_key(layer):
    model = {"controls": Control, "targets": Target, "tasks": Task, "runs": Run}.get(layer)
    if model is None:
        model = record_model(records.ACCOUNTS, schema="record")
    return model, Control.batch_id if layer == "controls" else model.id


@contextmanager
def blocked(layer, pending, index=0):
    """第二连接用 UPDATE 锁阻止指定层；它也会阻止 Control 的 KEY SHARE。"""
    require_isolated()
    model, key = _model_key(layer)
    with store._connect() as conn:
        entities.rows(conn, select(key).where(key == pending[index][FIELDS[LAYERS.index(layer)]])
                      .with_for_update(of=model))
        yield


@contextmanager
def acquired(pending):
    require_isolated()
    with store._connect() as conn:
        try:
            yield candidate._lock_layers(conn, pending)
        finally:
            conn.rollback()


def probe_downstream_unlocked(layer, pending, index=0):
    """第三连接 NOWAIT 证明淘汰项的下游行没有被候选事务误锁。"""
    require_isolated()
    result = []
    with store._connect() as conn:
        for current, field in zip(LAYERS, FIELDS):
            if LAYERS.index(current) <= LAYERS.index(layer) or pending[index][field] is None:
                continue
            model, key = _model_key(current)
            entities.rows(conn, select(key).where(key == pending[index][field])
                          .with_for_update(of=model, nowait=True))
            result.append(current)
    return result


def account_none(runs):
    require_isolated()
    with store._connect() as conn:
        try:
            entities.change(conn, update(Run).where(Run.id == runs[0]["id"]).values(account_id=None))
            rows = original._located(conn, [run["id"] for run in runs])
            pending = {index: rows[run["id"]] for index, run in enumerate(runs)}
            return pending, candidate._lock_layers(conn, pending)
        finally:
            conn.rollback()


def fresh_round_change(pending):
    """五层锁后另一连接提交 Round 变化；后发复验必须取得新快照。"""
    require_isolated()
    with store._connect() as conn:
        try:
            layers = candidate._lock_layers(conn, pending)
            with store._connect() as writer:
                entities.change(writer, update(Round).where(
                    Round.id == next(iter(pending.values()))["_round_id"]
                ).values(control_action="request_stop"))
            return layers, original._revalidated(conn, [row["id"] for row in pending.values()])
        finally:
            conn.rollback()


def _prepare_once(function, runs):
    with store._connect() as conn:
        try:
            results = [{} for _run in runs]
            with batch_facts.count_statements() as measured:
                prepared, limits = function(conn, [{"run_id": run["id"]} for run in runs], results)
            queries = [query for query in measured["queries"] if query.lstrip().startswith(("SELECT ", "WITH "))]
            return {"prepared": prepared, "limits": limits, "results": results, "queries": queries}
        finally:
            conn.rollback()


def compare_prepare(runs):
    from tests.storage_support.managed_admission_lock_baseline import separate_layers
    require_isolated()
    locate(runs)  # 排除首次 ORM 方言初始化探测，不改变待测 SQL。
    with patch.object(original, "_lock_layers", separate_layers):
        baseline = _prepare_once(original._prepare, runs)
    return baseline, _prepare_once(original._prepare, runs)


def control_fallback(runs, pending):
    require_isolated()
    with blocked("controls", pending):
        return _prepare_once(original._prepare, runs)


class _Explain(Executable, ClauseElement):
    inherit_cache = False

    def __init__(self, statement):
        self.statement = statement


@compiles(_Explain, "postgresql")
def _compile_explain(element, compiler, **kwargs):
    from sqlalchemy import JSON
    statement = compiler.process(element.statement, **kwargs)
    # EXPLAIN 实际只有一列；不能继承内部 SELECT 的多列 result map。
    compiler._result_columns.clear()
    compiler._add_to_result_map("QUERY PLAN", "QUERY PLAN", ("QUERY PLAN",), JSON())
    return "EXPLAIN (VERBOSE, FORMAT JSON) " + statement


def explain(pending):
    require_isolated()
    with store._connect() as conn:
        statement = candidate._build_statement(pending)
        return entities.rows(conn, _Explain(statement))[0]["QUERY PLAN"]


def walk_plan(value):
    if isinstance(value, dict):
        if "Node Type" in value:
            yield value
        for child in value.values():
            yield from walk_plan(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk_plan(child)


def plan_facts(plan):
    nodes = list(walk_plan(plan))
    ctes = {node["Subplan Name"][4:]: node for node in nodes
            if node.get("Subplan Name", "").startswith("CTE ")}
    edges, layers = [], {}
    for layer in LAYERS:
        subtree = list(walk_plan(ctes[f"locked_{layer}"]))
        layers[layer] = sum(node["Node Type"] == "LockRows" for node in subtree)
    for previous, current in zip(LAYERS, LAYERS[1:]):
        barrier_name = f"frontier_{previous}"
        barrier = list(walk_plan(ctes[barrier_name]))
        lock = list(walk_plan(ctes[f"locked_{current}"]))
        initplans = [node for node in lock if node.get("Parent Relationship") == "InitPlan"]
        edges.append({"previous": previous, "current": current,
            "aggregate": any(node["Node Type"] == "Aggregate" and not node.get("Group Key") for node in barrier),
            "consumes_previous": any(node.get("CTE Name") == f"locked_{previous}" for node in barrier),
            "scalar_initplan": any(any(child.get("CTE Name") == barrier_name for child in walk_plan(node))
                                   for node in initplans)})
    return {"lock_rows": sum(node["Node Type"] == "LockRows" for node in nodes), "layers": layers, "edges": edges}


def explain_facts(pending):
    """计划留在测试数据层，外层只接收脱离驱动的布尔和计数。"""
    return plan_facts(explain(pending))


def compile_facts():
    """SQL 构造与编译只在测试数据层，外层不接收语句或SQL。"""
    import re
    from sqlalchemy.dialects import postgresql
    pending = {0: {"_batch_id": 11, "_target_id": 12, "account_id": 13, "task_id": 14, "id": 15}}
    sql = str(candidate._build_statement(pending).compile(dialect=postgresql.dialect()))
    return {"cast_count": sql.count("CAST("), "raw_any": bool(re.search(r"\bANY\s*\(\s*SELECT\b", sql))}
