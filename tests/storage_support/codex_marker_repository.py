"""仅模拟 Codex 标记仓储的 xmin 和独立读回，不建立数据库连接。"""

import json
from unittest.mock import Mock, patch


def marker_repository(stack, row):
    from core.storage import postgres, records

    state = dict(row)
    state.setdefault("filename", "synthetic.json")
    write = Mock()

    def read(connection, filename, *, for_update=False):
        return dict(state) if state.get('filename') == filename else None

    def patch_marker(connection, original, changes):
        # 维持历史观测接口，业务替身只模拟仓储的版本守卫和写入事实。
        params = (json.dumps(dict(changes)), '', int(original['id']),
                  str(original['filename']), str(original['__record_version']))
        write('UPDATE codex_credentials', params)
        if (str(state['__record_version']) != str(original['__record_version'])
                or state.get('filename') != original.get('filename')):
            return False
        state.update(changes)
        state['__record_version'] = str(int(state['__record_version']) + 1)
        return True

    connection = Mock()
    connection.__enter__ = Mock(return_value=connection)
    connection.__exit__ = Mock(return_value=False)
    cursor = Mock()
    cursor.__enter__ = Mock(return_value=cursor)
    cursor.__exit__ = Mock(return_value=False)
    connection.cursor.return_value = cursor
    stack.enter_context(patch.object(postgres, "connect", return_value=connection))
    from core.storage.codex import refresh_markers
    stack.enter_context(patch.object(refresh_markers, 'read_settlement_marker', side_effect=read))
    stack.enter_context(patch.object(refresh_markers, 'patch_settlement_marker', side_effect=patch_marker))
    stack.enter_context(patch.object(records, "init", side_effect=AssertionError("cleanup attempted DDL")))
    return write
