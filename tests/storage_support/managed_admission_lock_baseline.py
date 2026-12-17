"""准入锁链测试的旧五层读取基准；只供隔离测试对照，不进入生产导入。"""
from sqlalchemy import select
from core.storage import records
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_bulk_models import OperationBatchControl as Control, OperationTargetRound as Target
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task
from core.storage.orm.record_entities import entity_row, record_model
from tests.storage_support.isolation import require_isolated


def _rows(conn, model, ids, *, control=False):
    if not ids:
        return {}
    key = Control.batch_id if control else model.id
    statement = select(*entities.columns(model)).where(entities.any_values(key, sorted(ids))).order_by(key)
    statement = statement.with_for_update(of=model, read=control, key_share=control, skip_locked=True)
    return {int(row["batch_id"] if control else row["id"]): row for row in entities.rows(conn, statement)}


def _accounts(conn, ids):
    if not ids:
        return {}
    model = record_model(records.ACCOUNTS, schema="record")
    statement = select(model).where(entities.any_values(model.id, sorted(ids))).order_by(model.id) \
        .with_for_update(of=model, skip_locked=True)
    with entities.runtime_session(conn) as session:
        return {int(account.id): records.merge_row(records.ACCOUNTS, entity_row(records.ACCOUNTS, account))
                for account in session.scalars(statement)}


def separate_layers(conn, pending):
    """复现改动前每层读取及立即收敛，结果交回同一正式 _prepare 判断。"""
    require_isolated()
    pending = dict(pending)

    def retain(field, found):
        for index, row in tuple(pending.items()):
            if row.get(field) and int(row[field]) not in found:
                del pending[index]

    controls = _rows(conn, Control, {row["_batch_id"] for row in pending.values()}, control=True)
    retain("_batch_id", controls)
    targets = _rows(conn, Target, {row["_target_id"] for row in pending.values()})
    retain("_target_id", targets)
    accounts = _accounts(conn, {row["account_id"] for row in pending.values() if row["account_id"]})
    retain("account_id", accounts)
    tasks = _rows(conn, Task, {row["task_id"] for row in pending.values()})
    retain("task_id", tasks)
    runs = _rows(conn, Run, {row["id"] for row in pending.values()})
    return controls, targets, accounts, tasks, runs
