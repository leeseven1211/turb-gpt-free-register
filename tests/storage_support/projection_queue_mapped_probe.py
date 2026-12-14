"""既有队列锁入口的离线映射观测；不建立连接、不执行数据库操作。"""
from unittest.mock import patch

from core.storage.operations import projection_orm, store


def lock_request(batch_id: int):
    observed = []

    def execute_rows(cur, statement):
        observed.append(statement)
        return [{'id': batch_id}]

    with patch.object(projection_orm, 'execute_rows', side_effect=execute_rows):
        row = store._lock_existing_projection_queue(object(), batch_id)
    return row, [{
        'tables': {table.name for table in statement.get_final_froms()},
        'locked': statement._for_update_arg is not None,
        'parameters': tuple(statement.compile().params.values()),
    } for statement in observed]
