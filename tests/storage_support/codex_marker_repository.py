"""仅模拟 Codex 标记仓储的 xmin 和独立读回，不建立数据库连接。"""

import json
from unittest.mock import Mock, patch


def marker_repository(stack, row):
    from core.storage import postgres, records

    cursor = Mock()
    cursor.__enter__ = Mock(return_value=cursor)
    cursor.__exit__ = Mock(return_value=False)
    cursor.rowcount = 1
    write = Mock()
    state = dict(row)
    state.setdefault("filename", "synthetic.json")

    def execute(sql, params):
        if sql.startswith("UPDATE "):
            write(sql, params)
            if str(state["__record_version"]) == str(params[-1]):
                state.update(json.loads(params[0]))
                state["__record_version"] = str(int(state["__record_version"]) + 1)
            else:
                cursor.rowcount = 0

    def fetchone():
        raw = {
            key: value
            for key, value in state.items()
            if key in records.CODEX_CREDENTIALS.promoted or key in {"id", "__record_version"}
        }
        raw["data"] = {
            key: value
            for key, value in state.items()
            if key not in records.CODEX_CREDENTIALS.promoted
            and key not in {"id", "__record_version"}
        }
        return raw

    cursor.execute.side_effect = execute
    cursor.fetchone.side_effect = fetchone
    connection = Mock()
    connection.__enter__ = Mock(return_value=connection)
    connection.__exit__ = Mock(return_value=False)
    connection.cursor.return_value = cursor
    stack.enter_context(patch.object(postgres, "connect", return_value=connection))
    stack.enter_context(
        patch.object(records, "init", side_effect=AssertionError("cleanup attempted DDL"))
    )
    return write
