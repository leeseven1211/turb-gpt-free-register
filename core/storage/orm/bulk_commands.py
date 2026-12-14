"""批量仓储的映射语句执行；沿用调用游标的连接和事务。"""

from sqlalchemy import select

from core.storage.orm.runtime_access import columns, runtime_session


class BulkResult:
    """退出短 ORM 会话前取尽结果，保留仓储的字典与 rowcount 契约。"""

    def __init__(self, result):
        self.rowcount = getattr(result, "rowcount", -1)
        self._rows = list(result.mappings()) if getattr(result, "returns_rows", True) else []
        self._index = 0

    def fetchone(self):
        if self._index >= len(self._rows):
            return None
        row = self._rows[self._index]
        self._index += 1
        return dict(row)

    def fetchall(self):
        rows = [dict(row) for row in self._rows[self._index :]]
        self._index = len(self._rows)
        return rows


def execute(cur, statement):
    with runtime_session(cur.connection) as session:
        result = session.execute(statement, execution_options={"synchronize_session": False})
        return BulkResult(result)


def required(cur, statement, *, code="not_found"):
    from core.storage.operations.bulk_common import BulkError

    row = execute(cur, statement).fetchone()
    if row is None:
        raise BulkError(code, "请求的批量资源不存在", 404)
    return row


def all_columns(model):
    return select(*columns(model))


def payload(value):
    """保留批量管理原 JSON 编码兼容：日期等对象沿用 default=str。"""
    import json
    from core.storage.operations.bulk_common import dumps

    return json.loads(dumps(value))
