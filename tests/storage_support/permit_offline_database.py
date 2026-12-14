"""结算许可合成数据库，只记录SQL与回执，永不连接外部数据库。"""
import re


class _Database:
    """Stateful SQL boundary for permit release/recovery, with no actual connection."""
    def __init__(self, rows):
        self.autocommit = False
        self.connection = self
        self.rows = rows
        self.writes = []
        self.last = ""
        self.params = ()
        self.rowcount = 0
        self.queries = []

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def cursor(self, **_):
        return self

    def execute(self, query, params=None):
        self.named_parameters = params if isinstance(params, dict) else None
        sql = " ".join(str(query).split())
        if self.named_parameters is not None:
            ordered = []
            def parameter(match):
                ordered.append(params[match[1]])
                return "%s"
            sql = re.sub(r"%\(([^)]+)\)s(?:::[A-Z0-9_\[\]]+)?", parameter, sql)
            params = tuple(ordered)
            sql = re.sub(r'"[^"]+"\.(operation_\w+)\.', "", sql)
            sql = re.sub(r"\s*=\s*%s", "=%s", sql)
        self.last, self.params = sql, params
        self.queries.append((self.last, params))
        self.rowcount = 0
        if self.last.startswith("UPDATE") and "operation_execution_permits" in self.last and "released_at=now()" in self.last:
            if self.named_parameters is None:
                reason, permit_id, execution_id = params
            else:
                reason, permit_id, execution_id = (self.named_parameters[key]
                    for key in ("release_reason", "permit_id_1", "execution_id_1"))
            for row in self.rows:
                if row["permit_id"] == permit_id and row["execution_id"] == execution_id and not row.get("released_at"):
                    row.update(released_at=True, release_reason=reason)
                    self.rowcount += 1
        if self.last.lstrip().startswith("UPDATE"):
            self.writes.append((self.last, params))

    def fetchall(self):
        return self.rows

    def fetchone(self):
        if "to_regclass" in self.last:
            return ("present",)
        if "WHERE permit_id=%s AND execution_id=%s" in self.last:
            return next((row for row in self.rows if (row["permit_id"], row["execution_id"]) == tuple(self.params)), None)
        if "SELECT task_uuid FROM" in self.last:
            return {"task_uuid": "task-original"}
        if "SELECT task_type, batches" in self.last:
            return {"task_type": "", "batches": {}}
        return None


class _AdmissionDatabase(_Database):
    def __init__(self):
        super().__init__([])
        self.ticket = None
        self.claimed = False

    def transaction(self):
        return self

    def execute(self, query, params=None):
        super().execute(query, params)
        if "INSERT INTO" in self.last and "operation_execution_permits" in self.last:
            import json
            payload = self.named_parameters["metadata"] if self.named_parameters is not None else params[-1]
            self.ticket = (json.loads(payload) if isinstance(payload, str) else payload).get("settlement_ticket")
            self.claimed_before_insert = self.claimed


