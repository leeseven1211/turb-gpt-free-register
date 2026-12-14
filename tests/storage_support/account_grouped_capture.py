"""账号用例共用样本与替身；不执行真实远端操作。"""
from copy import deepcopy

class _SqlCaptureCursor:
    """记录列表的只读 SQL，并模拟共用查询返回的总数行。"""

    def __init__(self, statements):
        self.statements = statements

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, sql, params=()):
        text = str(sql)
        if not text.lstrip().upper().startswith(("SELECT", "WITH", "SET LOCAL JIT = OFF")):
            raise AssertionError("account list capture emitted a non-SELECT")
        self.statements.append((text, deepcopy(list(params))))

    def fetchone(self):
        return {"total": 0, "latest": None}

    def fetchall(self):
        if "FULL JOIN summary ON FALSE" in self.statements[-1][0]:
            return [{"id": None, "facet": None, "value": None, "count": 0, "latest": None}]
        if "__matched_total" in self.statements[-1][0]:
            return [{"id": None, "__matched_total": 0, "__matched_latest": None}]
        return []

class _SqlCaptureConnection:
    def __init__(self, statements):
        self.statements = statements

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def cursor(self, *_args, **_kwargs):
        return _SqlCaptureCursor(self.statements)
