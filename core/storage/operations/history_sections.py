"""历史记录的证据关联、各表快照和有界读取。"""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import delete, select, union

from core.storage.operations.common import _table as table
from core.storage.orm.array_predicates import array_member
from core.storage.orm.operation_commands import first, operation_session, rows
from core.storage.orm.operation_entities import OperationEvent, OperationRun
from core.storage.orm.operation_runtime_entities import OperationBatchItem


def _primary_event_versions(cur, task_ids):
    """仅按已保存的四个主证据编号查询实表，同时核对事件的 Task 和 Run 归属。"""
    cur.execute(f"""SELECT e.id, e.xmin::text AS version
        FROM {table('operation_runs')} r
        CROSS JOIN generate_series(0, 3) AS slot(i)
        CROSS JOIN LATERAL (SELECT (r.diagnostic #> '{{basis,evidence_tokens}}')->>slot.i AS token) ref
        JOIN {table('operation_events')} e ON e.run_id=r.id AND e.task_id=r.task_id AND e.id=CASE
            WHEN ref.token ~ '^[1-9][0-9]{{0,18}}:[0-9a-f]{{32}}$'
                AND pg_input_is_valid(split_part(ref.token, ':', 1), 'bigint')
            THEN split_part(ref.token, ':', 1)::bigint END
        WHERE r.task_id=ANY(%s) AND r.diagnostic IS NOT NULL""", (task_ids,))
    return {row['id']: row['version'] for row in cur.fetchall()}


def _crossed_task_ids(cur, task_ids, event_ids, partial):
    """两条外键可指向不同任务。分别从子行和 Run 查出冲突，保留两侧任务。"""
    if not task_ids:
        return set()

    def mismatches(child, scope):
        return select(child.task_id.label('owner'), OperationRun.task_id.label('run_owner')).join(
            OperationRun, OperationRun.id == child.run_id,
        ).where(scope, child.task_id != OperationRun.task_id)

    # 事件分片只删除本页。整任务删除时，还要检查经 Run 外键级联触达的其他子行。
    branches = [mismatches(OperationEvent, array_member(OperationEvent.id, event_ids))]
    if not partial:
        by_run = array_member(OperationRun.task_id, task_ids)
        branches.extend((
            mismatches(OperationEvent, by_run),
            mismatches(OperationBatchItem, array_member(OperationBatchItem.task_id, task_ids)),
            mismatches(OperationBatchItem, by_run),
        ))
    conflicts = rows(cur.connection, union(*branches))
    return {owner for pair in conflicts for owner in pair.values()}.intersection(task_ids)


def _has_remaining_events(cur, task_ids, run_ids):
    """分别沿 Task 和 Run 索引探测残留，防止级联删除选页后追加的事件。"""
    if not task_ids and not run_ids:
        return False
    by_task = select(OperationEvent.id).where(array_member(OperationEvent.task_id, task_ids)).exists()
    by_run = select(OperationEvent.id).where(array_member(OperationEvent.run_id, run_ids)).exists()
    result = first(cur.connection, select(by_task.label('by_task'), by_run.label('by_run')))
    return result['by_task'] or result['by_run']


def _delete_rows(cur, model, ids, *conditions):
    # 即使目标集合为空，发出 DELETE 也会申请表级 ROW EXCLUSIVE 锁。
    if not ids:
        return 0
    with operation_session(cur.connection) as session:
        command = delete(model).where(array_member(model.id, ids), *conditions)
        return session.execute(command, execution_options={'synchronize_session': False}).rowcount


@dataclass(frozen=True)
class Section:
    relation: str
    where: str
    params: tuple
    keys: tuple = ('id',)

    def version_sql(self):
        if self.relation == 'operation_runs':
            return "(r.xmin::text || ':' || r.diagnostic_revision::text)"
        return 'r.xmin::text'

    def versions(self, cur, *, lock=False, limit=None):
        keys = ','.join(self.keys)
        sql = f"SELECT {keys},{self.version_sql()} AS _version FROM {table(self.relation)} r WHERE {self.where} ORDER BY {keys}"
        params = self.params
        if limit is not None:
            sql += ' LIMIT %s'
            params = (*params, limit)
        cur.execute(sql + (' FOR UPDATE OF r NOWAIT' if lock else ''), params)
        return {self.key(row): row['_version'] for row in cur.fetchall()}

    def key(self, row):
        return tuple(row[k] for k in self.keys)

    def pages(self):
        from core.storage.operations import history

        # The database returns at most one page. Its connection is returned before the first yield.
        end = None
        keys = ','.join(self.keys)
        while True:
            where = self.where
            params = self.params
            if end is not None:
                where += f" AND ({keys}) > ({','.join(['%s'] * len(end))})"
                params = (*params, *end)
            with history._database() as conn, conn.cursor() as cur:
                cur.execute(f"""WITH page AS MATERIALIZED (
                    SELECT r.*,{self.version_sql()} AS _version,octet_length(row_to_json(r)::text) AS _bytes
                    FROM {table(self.relation)} r WHERE {where} ORDER BY {keys} LIMIT %s
                ), sized AS (SELECT page.*,sum(_bytes) OVER (ORDER BY {keys}) AS _total FROM page)
                SELECT * FROM sized WHERE _total <= %s OR _total=_bytes ORDER BY {keys}""",
                            (*params, history._READ_ROWS, history._PAGE_BYTES))
                rows = cur.fetchall()
            if not rows:
                return
            end = self.key(rows[-1])
            yield rows


def _sections(task_ids, batch_ids, event_ids):
    run_scope = f"SELECT id FROM {table('operation_runs')} WHERE task_id=ANY(%s)"
    related_run = f'run_id IN ({run_scope})'
    dependency = f"""EXISTS (SELECT FROM {table('operation_tasks')} t WHERE t.id=ANY(%s)
        AND ((r.parent_source_system=t.source_system AND r.parent_source_id IN (t.source_id,t.id::text))
          OR (r.child_source_system=t.source_system AND r.child_source_id IN (t.source_id,t.id::text))))"""
    return {
        'tasks': Section('operation_tasks', 'id=ANY(%s)', (task_ids,)),
        'runs': Section('operation_runs', 'task_id=ANY(%s)', (task_ids,)),
        'events': Section('operation_events', 'id=ANY(%s) AND task_id=ANY(%s)', (event_ids, task_ids)),
        'diagnostic_revisions': Section('operation_diagnostic_revisions', related_run, (task_ids,)),
        'diagnostic_manifests': Section('operation_diagnostic_manifests', 'task_id=ANY(%s)', (task_ids,)),
        'resources': Section('operation_resources', related_run, (task_ids,)),
        'leases': Section('account_operation_leases', related_run, (task_ids,), ('run_id','account_id','resource_family')),
        'batch_items': Section('operation_batch_items', 'task_id=ANY(%s)', (task_ids,)),
        'batches': Section('operation_batches', 'id=ANY(%s)', (batch_ids,)),
        'projection_queue': Section('operation_projection_queue', 'batch_id=ANY(%s)', (batch_ids,)),
        'dependencies': Section('operation_task_dependencies', dependency, (task_ids,)),
    }
