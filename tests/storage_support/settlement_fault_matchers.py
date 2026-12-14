"""固定故障点兼容 PostgreSQL 原生与 ORM 编译的标识符和命名参数。"""
import re


def _statement(statement):
    return " ".join(str(statement).replace('"', '').split()).casefold()


def targets(statement, verb, table):
    normalized = _statement(statement)
    prefix = "insert into" if verb == "insert" else "delete from" if verb == "delete" else verb
    return bool(re.match(rf"^{prefix}\s+(?:[a-z0-9_]+\.)?{re.escape(table)}(?:\s|\()", normalized))


def lease_delete(statement, params, run_id, token):
    if not targets(statement, "delete", "account_operation_leases"):
        return False
    if isinstance(params, dict):
        return run_id in params.values() and token in params.values()
    return tuple(params or ()) == (run_id, token)


def permit_release(statement, params, permit_id, execution_id):
    normalized = _statement(statement)
    if not targets(statement, "update", "operation_execution_permits"):
        return False
    if not re.search(r"\breleased_at\s*=\s*now\(\)", normalized):
        return False
    if isinstance(params, dict):
        return permit_id in params.values() and execution_id in params.values()
    return tuple(params or ())[-2:] == (permit_id, execution_id)
